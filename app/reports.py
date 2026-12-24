"""pandas analysis and matplotlib charts."""
import base64
import io
from datetime import date, timedelta

import pandas as pd
from matplotlib.figure import Figure

from . import models

SLOW_DAYS = 30
SLOW_UNITS = 5  # fewer units than this in SLOW_DAYS counts as slow-moving


def sales_frame(db, start, end):
    return pd.read_sql_query(
        "SELECT sale_id, sale_date, total_amount / 100.0 AS total FROM sales"
        " WHERE sale_date BETWEEN ? AND ?",
        db, params=(start.isoformat(), end.isoformat()))


def items_frame(db, start, end):
    """One row per bill line, with the bill discount shared in proportion."""
    df = pd.read_sql_query(
        "SELECT s.sale_id, s.discount, s.total_amount, p.product_id, p.name, p.category,"
        "       i.quantity, i.quantity * i.price AS gross"
        " FROM sale_items i JOIN sales s USING (sale_id) JOIN products p USING (product_id)"
        " WHERE s.sale_date BETWEEN ? AND ?",
        db, params=(start.isoformat(), end.isoformat()))
    df["revenue"] = df["gross"] * df["total_amount"] / (df["total_amount"] + df["discount"]) / 100
    return df


def period_report(sales, freq):
    """freq: 'D' for daily, 'M' for monthly."""
    if sales.empty:
        return pd.DataFrame(columns=["period", "bills", "revenue"])
    width = 10 if freq == "D" else 7
    return (sales.assign(period=sales["sale_date"].str[:width])
            .groupby("period", as_index=False)
            .agg(bills=("sale_id", "count"), revenue=("total", "sum"))
            .round({"revenue": 2}))


def top_products(items, metric="revenue", limit=10):
    return (items.groupby(["product_id", "name"], as_index=False)[["quantity", "revenue"]].sum()
            .sort_values(metric, ascending=False).head(limit).round({"revenue": 2}))


def category_share(items, metric="revenue"):
    df = items.groupby("category", as_index=False)[["quantity", "revenue"]].sum()
    total = df[metric].sum()
    df["share"] = (df[metric] / total * 100).round(1) if total else 0.0
    return df.sort_values(metric, ascending=False).round({"revenue": 2})


def slow_moving(db, today=None):
    today = today or date.today()
    since = (today - timedelta(days=SLOW_DAYS - 1)).isoformat()
    return pd.read_sql_query(
        "SELECT p.name, p.category, p.stock_qty, COALESCE(SUM(x.quantity), 0) AS units_sold"
        " FROM products p LEFT JOIN ("
        "   SELECT i.product_id, i.quantity FROM sale_items i JOIN sales s USING (sale_id)"
        "   WHERE s.sale_date BETWEEN ? AND ?) x USING (product_id)"
        " WHERE p.is_active = 1 GROUP BY p.product_id HAVING units_sold < ?"
        " ORDER BY units_sold, p.stock_qty DESC",
        db, params=(since, today.isoformat(), SLOW_UNITS))


def low_stock(db):
    return pd.DataFrame(
        [(p["name"], p["category"], p["stock_qty"], p["reorder_level"])
         for p in models.search_products(db, status="low")],
        columns=["name", "category", "stock_qty", "reorder_level"])


def expiring(db, today=None):
    today = today or date.today()
    rows = models.search_products(db, status="expiring", today=today)
    df = pd.DataFrame(
        [(p["name"], p["category"], p["stock_qty"], p["expiry_date"]) for p in rows
         if p["stock_qty"] > 0],
        columns=["name", "category", "stock_qty", "expiry_date"])
    df["status"] = ["Expired" if d < today.isoformat() else "Expiring" for d in df["expiry_date"]]
    return df.sort_values("expiry_date")


def kpis(db, start, end):
    sales, items = sales_frame(db, start, end), items_frame(db, start, end)
    revenue = float(sales["total"].sum())
    stock_units = db.execute(
        "SELECT COALESCE(SUM(stock_qty), 0) FROM products WHERE is_active = 1").fetchone()[0]
    share = category_share(items)
    return {
        "revenue": revenue,
        "bills": len(sales),
        "average_bill": revenue / len(sales) if len(sales) else 0.0,
        # Approximation: stock history is not stored, so current stock stands in for average stock.
        "turnover": float(items["quantity"].sum()) / stock_units if stock_units else 0.0,
        "low_stock": len(low_stock(db)),
        "top_category": share.iloc[0]["category"] if len(share) else "-",
        "top_share": float(share.iloc[0]["share"]) if len(share) else 0.0,
    }


def chart(labels, values, title, ylabel, kind="bar"):
    """Return the chart as a base64 PNG, or None if there is no data."""
    if len(labels) == 0:
        return None
    fig = Figure(figsize=(9, 4), layout="constrained")
    ax = fig.subplots()
    labels, values = list(labels), list(values)
    if kind == "line":
        ax.plot(labels, values, color="#2e7d32", marker="o" if len(labels) < 32 else None)
        step = max(1, len(labels) // 10)
        ax.set_xticks(range(0, len(labels), step), labels[::step], rotation=45, ha="right")
        ax.set_ylim(bottom=0)
    elif kind == "barh":
        ax.barh(labels[::-1], values[::-1], color="#2e7d32")
    else:
        ax.bar(labels, values, color="#2e7d32")
    ax.set_title(title)
    (ax.set_xlabel if kind == "barh" else ax.set_ylabel)(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=110)
    return base64.b64encode(buffer.getvalue()).decode()
