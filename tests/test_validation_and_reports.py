from datetime import date, datetime

import pytest

from app import models, reports
from app.utils import ValidationError, csv_safe

GOOD = {"name": "Rice", "category": "Grains", "unit_price": "99.50",
        "stock_qty": "5", "reorder_level": "2", "expiry_date": "2027-01-31"}


@pytest.mark.parametrize("field,value", [
    ("name", " "), ("unit_price", "-1"), ("unit_price", "0"), ("stock_qty", "-3"),
    ("reorder_level", "x"), ("expiry_date", "2027-02-30"), ("expiry_date", "31/01/2027")])
def test_invalid_product_rejected(db, field, value):
    with pytest.raises(ValidationError):
        models.save_product(db, {**GOOD, field: value})


def test_duplicate_name_rejected_but_reusable_after_delete(db):
    pid = models.save_product(db, GOOD)
    with pytest.raises(ValidationError, match="already exists"):
        models.save_product(db, {**GOOD, "name": "rice"})
    models.delete_product(db, pid)
    assert models.save_product(db, GOOD) != pid


def test_import_is_all_or_nothing(db):
    with pytest.raises(ValidationError, match="Line 3"):
        models.import_products(db, [GOOD, {**GOOD, "name": "Dal", "stock_qty": "-1"}])
    assert models.search_products(db) == []


def test_import_adds_then_updates(db):
    assert models.import_products(db, [GOOD]) == (1, 0)
    assert models.import_products(db, [{**GOOD, "stock_qty": "8"}]) == (0, 1)
    assert models.search_products(db)[0]["stock_qty"] == 8


def test_revenue_kpis_and_discount_share(db, milk):
    models.create_sale(db, 2, [(milk, 2)], "10", now=datetime(2026, 3, 5, 10))
    models.create_sale(db, 2, [(milk, 1)], now=datetime(2026, 3, 6, 10))
    start, end = date(2026, 3, 1), date(2026, 3, 31)
    kpi = reports.kpis(db, start, end)
    assert (kpi["revenue"], kpi["bills"], kpi["average_bill"]) == (140.0, 2, 70.0)
    assert (kpi["top_category"], kpi["top_share"]) == ("Dairy", 100.0)
    assert reports.items_frame(db, start, end)["revenue"].sum() == pytest.approx(140.0)
    assert list(reports.period_report(reports.sales_frame(db, start, end), "M")["revenue"]) == [140.0]


def test_slow_moving_and_low_stock(db, milk):
    today = date(2026, 3, 30)
    assert list(reports.slow_moving(db, today)["name"]) == ["Milk"]
    models.create_sale(db, 2, [(milk, 8)], now=datetime(2026, 3, 20))
    assert reports.slow_moving(db, today).empty
    assert list(reports.low_stock(db)["name"]) == ["Milk"]


def test_csv_formula_is_neutralised():
    assert csv_safe("=1+1") == "'=1+1"
    assert csv_safe(5) == 5
