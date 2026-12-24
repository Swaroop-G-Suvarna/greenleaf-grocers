import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app, models  # noqa: E402
from app.database import connect  # noqa: E402


@pytest.fixture
def app(tmp_path):
    """Every test gets its own empty database in a temporary folder."""
    return create_app({"DATABASE": str(tmp_path / "test.db"), "SECRET_KEY": "test",
                       "TESTING": True, "CSRF_ENABLED": False})


@pytest.fixture
def db(app):
    conn = connect(app.config["DATABASE"])
    models.create_user(conn, "admin", "admin123", "admin")
    models.create_user(conn, "cashier", "cashier123", "cashier")
    yield conn
    conn.close()


@pytest.fixture
def milk(db):
    return models.save_product(db, {"name": "Milk", "category": "Dairy", "unit_price": "50",
                                    "stock_qty": "10", "reorder_level": "3", "expiry_date": ""})


@pytest.fixture
def client(app, db):
    return app.test_client()


def login(client, username):
    return client.post("/login", data={"username": username, "password": f"{username}123"})
