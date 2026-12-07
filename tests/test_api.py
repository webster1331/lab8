def test_get_products(client):
    response = client.get("/api/products")

    assert response.status_code == 200
    assert len(response.json) >= 4


def test_get_existing_product(client):
    response = client.get("/api/products/1")

    assert response.status_code == 200
    assert response.json["name"] == "Xiaomi 13"


def test_add_product(client):
    response = client.post(
        "/api/products",
        json={"name": "iPhone 16", "price": 25000}
    )

    assert response.status_code == 201
    assert response.json["message"] == "Товар додано"


def test_add_product_without_name(client):
    response = client.post(
        "/api/products",
        json={"price": 1000}
    )

    assert response.status_code == 400


def test_get_missing_product(client):
    response = client.get("/api/products/99999")

    assert response.status_code == 404