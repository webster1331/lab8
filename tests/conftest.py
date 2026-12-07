import pytest
from app import app, init_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Окрема база даних для кожного тесту
    test_db = tmp_path / "test.db"

    monkeypatch.setitem(app.config, "DATABASE", str(test_db))
    monkeypatch.setitem(app.config, "TESTING", True)

    # Створюємо таблиці та тестові товари
    init_db()

    with app.test_client() as client:
        yield client