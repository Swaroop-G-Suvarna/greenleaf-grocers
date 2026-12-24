from datetime import datetime

import pytest

from app import models
from app.utils import ValidationError


def stock(db, pid):
    return models.get_product(db, pid)["stock_qty"]


def test_bill_total_discount_and_stock_deduction(db, milk):
    sale_id = models.create_sale(db, 2, [(milk, 3)], "10")
    sale, items = models.get_sale(db, sale_id)
    assert (sale["discount"], sale["total_amount"]) == (1500, 13500)
    assert items[0]["amount"] == 15000
    assert stock(db, milk) == 7


def test_cannot_oversell_even_across_two_lines(db, milk):
    with pytest.raises(ValidationError, match="in stock"):
        models.create_sale(db, 2, [(milk, 6), (milk, 6)])
    assert stock(db, milk) == 10


def test_failed_bill_changes_nothing(db, milk):
    with pytest.raises(ValidationError):
        models.create_sale(db, 2, [(milk, 1), (999, 1)])
    assert stock(db, milk) == 10
    assert db.execute("SELECT COUNT(*) FROM sales").fetchone()[0] == 0


@pytest.mark.parametrize("quantity", ["-1", "0", "1.5", "abc", ""])
def test_bad_quantity_rejected(db, milk, quantity):
    with pytest.raises(ValidationError):
        models.create_sale(db, 2, [(milk, quantity)])


@pytest.mark.parametrize("discount", ["-5", "101", "NaN", "Infinity", "free"])
def test_bad_discount_rejected(db, milk, discount):
    with pytest.raises(ValidationError):
        models.create_sale(db, 2, [(milk, 1)], discount)


def test_empty_bill_rejected(db):
    with pytest.raises(ValidationError):
        models.create_sale(db, 2, [])


def test_expired_product_cannot_be_sold(db, milk):
    db.execute("UPDATE products SET expiry_date = '2026-01-01' WHERE product_id = ?", (milk,))
    with pytest.raises(ValidationError, match="expired"):
        models.create_sale(db, 2, [(milk, 1)], now=datetime(2026, 1, 2))
