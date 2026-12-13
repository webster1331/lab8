
from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import os

app = Flask(__name__)
app.config["DATABASE"] = os.environ.get("DATABASE_PATH", "shop.db")


def get_db():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@app.route("/health")
def health():
    try:
        db = get_db()
        db.execute("SELECT 1")
        db.close()
        return {"status": "healthy"}, 200
    except sqlite3.Error:
        return {"status": "unhealthy"}, 500


def init_db():
    db = get_db()

    db.executescript("""
    CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        message TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer TEXT NOT NULL,
        status TEXT DEFAULT 'Нове'
    );

    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        product_id INTEGER,
        quantity INTEGER,
        FOREIGN KEY(order_id) REFERENCES orders(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """)

    count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]

    if count == 0:
        db.executemany(
            "INSERT INTO products (name, price) VALUES (?, ?)",
            [
                ("Xiaomi 13", 12000),
                ("Samsung Galaxy S24", 18000),
                ("Навушники JBL", 1500),
                ("Ноутбук Acer Nitro 5", 28000)
            ]
        )

    db.commit()
    db.close()


# Головна сторінка: пошук і сортування товарів

@app.route("/")
def index():
    search = request.args.get("search", "").strip()
    sort = request.args.get("sort", "")

    order = {
        "cheap": "price ASC",
        "expensive": "price DESC"
    }

    order_by = order.get(sort, "id ASC")

    db = get_db()

    products = db.execute(
        f"SELECT * FROM products WHERE name LIKE ? ORDER BY {order_by}",
        (f"%{search}%",)
    ).fetchall()

    feedback = db.execute(
        "SELECT * FROM feedback"
    ).fetchall()

    db.close()

    return render_template(
        "index.html",
        products=products,
        feedback=feedback,
        search=search,
        sort=sort
    )


# Відгуки

@app.route("/feedback", methods=["POST"])
def add_feedback():
    name = request.form.get("name", "").strip()
    message = request.form.get("message", "").strip()

    if not name or not message:
        return redirect(url_for("index"))

    db = get_db()
    db.execute(
        "INSERT INTO feedback (name, message) VALUES (?, ?)",
        (name, message)
    )
    db.commit()
    db.close()

    return redirect(url_for("index"))


@app.route("/edit_feedback/<int:id>", methods=["GET", "POST"])
def edit_feedback(id):
    db = get_db()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        message = request.form.get("message", "").strip()

        if not name or not message:
            db.close()
            return redirect(url_for("admin"))

        db.execute(
            "UPDATE feedback SET name = ?, message = ? WHERE id = ?",
            (name, message, id)
        )
        db.commit()
        db.close()

        return redirect(url_for("admin"))

    feedback = db.execute(
        "SELECT * FROM feedback WHERE id = ?", (id,)
    ).fetchone()

    db.close()

    return render_template("edit_feedback.html", item=feedback)


# Демонстрація API

@app.route("/api-demo")
def api_demo():
    return render_template("api-demo.html")


# Адміністративна панель

@app.route("/admin")
def admin():
    db = get_db()

    feedback = db.execute("SELECT * FROM feedback").fetchall()
    products = db.execute("SELECT * FROM products").fetchall()
    orders = db.execute("SELECT * FROM orders").fetchall()

    db.close()

    return render_template(
        "admin.html",
        feedback=feedback,
        products=products,
        orders=orders
    )


@app.route("/delete_feedback/<int:id>")
def delete_feedback(id):
    db = get_db()
    db.execute("DELETE FROM feedback WHERE id = ?", (id,))
    db.commit()
    db.close()

    return redirect(url_for("admin"))


# Додавання та видалення товарів

@app.route("/add_product", methods=["POST"])
def add_product():
    name = request.form.get("name", "").strip()
    price = request.form.get("price", "").strip()

    try:
        price = float(price)
        if not name or price <= 0:
            raise ValueError
    except ValueError:
        return redirect(url_for("admin"))

    db = get_db()
    db.execute(
        "INSERT INTO products (name, price) VALUES (?, ?)",
        (name, price)
    )
    db.commit()
    db.close()

    return redirect(url_for("admin"))


@app.route("/delete_product/<int:id>")
def delete_product(id):
    db = get_db()

    try:
        db.execute("DELETE FROM products WHERE id = ?", (id,))
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()

    db.close()

    return redirect(url_for("admin"))


# Створення замовлень

@app.route("/order/<int:product_id>", methods=["POST"])
def create_order(product_id):
    customer = request.form.get("customer", "").strip()

    if not customer:
        return redirect(url_for("index"))

    db = get_db()

    product = db.execute(
        "SELECT id FROM products WHERE id = ?", (product_id,)
    ).fetchone()

    if product is None:
        db.close()
        return redirect(url_for("index"))

    cursor = db.execute(
        "INSERT INTO orders (customer) VALUES (?)",
        (customer,)
    )

    order_id = cursor.lastrowid

    db.execute(
        "INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)",
        (order_id, product_id, 1)
    )

    db.commit()
    db.close()

    return redirect(url_for("index"))


@app.route("/update_order/<int:id>", methods=["POST"])
def update_order(id):
    status = request.form.get("status", "").strip()

    if not status:
        return redirect(url_for("admin"))

    db = get_db()
    db.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (status, id)
    )
    db.commit()
    db.close()

    return redirect(url_for("admin"))


# REST API

@app.route("/api/products", methods=["GET"])
def api_products():
    db = get_db()
    data = db.execute("SELECT * FROM products").fetchall()
    db.close()

    return jsonify([dict(x) for x in data]), 200


@app.route("/api/products/<int:id>", methods=["GET"])
def api_product(id):
    db = get_db()

    data = db.execute(
        "SELECT * FROM products WHERE id = ?", (id,)
    ).fetchone()

    db.close()

    if data is None:
        return jsonify({"error": "Товар не знайдено"}), 404

    return jsonify(dict(data)), 200


@app.route("/api/products", methods=["POST"])
def api_add_product():
    data = request.get_json(silent=True)

    if (
        not data
        or not isinstance(data.get("name"), str)
        or not data["name"].strip()
        or not isinstance(data.get("price"), (int, float))
        or isinstance(data.get("price"), bool)
        or data["price"] <= 0
    ):
        return jsonify({"error": "Вкажіть правильну назву та ціну"}), 400

    db = get_db()

    cursor = db.execute(
        "INSERT INTO products (name, price) VALUES (?, ?)",
        (data["name"].strip(), data["price"])
    )

    db.commit()
    new_id = cursor.lastrowid
    db.close()

    return jsonify({
        "id": new_id,
        "message": "Товар додано"
    }), 201


@app.route("/api/products/<int:id>", methods=["DELETE"])
def api_delete_product(id):
    db = get_db()

    product = db.execute(
        "SELECT * FROM products WHERE id = ?", (id,)
    ).fetchone()

    if product is None:
        db.close()
        return jsonify({"error": "Товар не знайдено"}), 404

    try:
        db.execute("DELETE FROM products WHERE id = ?", (id,))
        db.commit()
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({"error": "Товар є в замовленні"}), 409

    db.close()

    return jsonify({"message": "Товар видалено"}), 200


@app.route("/api/orders", methods=["GET"])
def api_orders():
    db = get_db()
    data = db.execute("SELECT * FROM orders").fetchall()
    db.close()

    return jsonify([dict(x) for x in data]), 200


@app.route("/api/orders", methods=["POST"])
def api_add_order():
    data = request.get_json(silent=True)

    if (
        not data
        or not isinstance(data.get("customer"), str)
        or not data["customer"].strip()
        or not isinstance(data.get("product_id"), int)
        or isinstance(data.get("product_id"), bool)
        or data["product_id"] <= 0
    ):
        return jsonify({"error": "Вкажіть customer та product_id"}), 400

    db = get_db()

    product = db.execute(
        "SELECT id FROM products WHERE id = ?",
        (data["product_id"],)
    ).fetchone()

    if product is None:
        db.close()
        return jsonify({"error": "Товар не знайдено"}), 404

    cursor = db.execute(
        "INSERT INTO orders (customer) VALUES (?)",
        (data["customer"].strip(),)
    )

    order_id = cursor.lastrowid

    db.execute(
        "INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, 1)",
        (order_id, data["product_id"])
    )

    db.commit()
    db.close()

    return jsonify({
        "order_id": order_id,
        "message": "Замовлення створено"
    }), 201


@app.route("/api/orders/<int:id>", methods=["PATCH"])
def api_update_order(id):
    data = request.get_json(silent=True)

    if not data or not data.get("status"):
        return jsonify({"error": "Вкажіть status"}), 400

    db = get_db()

    order = db.execute(
        "SELECT * FROM orders WHERE id = ?", (id,)
    ).fetchone()

    if order is None:
        db.close()
        return jsonify({"error": "Замовлення не знайдено"}), 404

    db.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (data["status"], id)
    )

    db.commit()
    db.close()

    return jsonify({"message": "Статус оновлено"}), 200


# Обробка помилки 404

@app.errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Ресурс не знайдено"}), 404

    return "Сторінку не знайдено", 404


# Запуск програми

if __name__ == "__main__":
    os.makedirs(
        os.path.dirname(app.config["DATABASE"]) or ".",
        exist_ok=True
    )

    init_db()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
