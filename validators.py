def validate_product(data):
    if not isinstance(data, dict):
        return False

    name = data.get("name")
    price = data.get("price")

    if not isinstance(name, str) or not name.strip():
        return False

    if isinstance(price, bool) or not isinstance(price, (int, float)):
        return False

    if price <= 0:
        return False

    return True