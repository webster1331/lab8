import pytest
from validators import validate_product


def test_valid_product():
    assert validate_product({"name": "Xiaomi 13", "price": 12000}) is True


def test_empty_name():
    assert validate_product({"name": "", "price": 12000}) is False


def test_negative_price():
    assert validate_product({"name": "Xiaomi 13", "price": -100}) is False


def test_zero_price():
    assert validate_product({"name": "Xiaomi 13", "price": 0}) is False


def test_missing_data():
    assert validate_product({}) is False