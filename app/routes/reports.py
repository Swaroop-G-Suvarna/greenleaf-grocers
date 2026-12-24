from datetime import date, timedelta

from flask import Blueprint, abort, flash, render_template, request

from .. import reports
from ..database import get_db
from ..utils import ValidationError, admin_required, csv_response, parse_date

bp = Blueprint("reports", __name__)


def date_range():
    end = date.today()
    start = end - timedelta(days=89)
    try:
        new_start = parse_date(request.args["start"], "Start date") if request.args.get("start") else start
        new_end = parse_date(request.args["end"], "End date") if request.args.get("end") else end
        if new_start > new_end:
            raise ValidationError("Start date must not be after end date.")
        return new_start, new_end
    except ValidationError as exc:
        flash(f"{exc} Showing the last 90 days.", "error")
        return start, end


@bp.route("/reports")
@admin_required
def index():
    db = get_db()
    start, end = date_range()
    metric = "quantity" if request.args.get("metric") == "quantity" else "revenue"
    label = "Units sold" if metric == "quantity" else "Revenue (Rs.)"
    sales, items = reports.sales_frame(db, start, end), reports.items_frame(db, start, end)
    daily, monthly = reports.period_report(sales, "D"), reports.period_report(sales, "M")
    for frame, width in ((daily, 10), (monthly, 7)):
        units = items.merge(sales[["sale_id", "sale_date"]], on="sale_id")
        totals = units.groupby(units["sale_date"].str[:width])["quantity"].sum()
        frame["quantity"] = frame["period"].map(totals).fillna(0).astype(int)
    top = reports.top_products(items, metric)
    share = reports.category_share(items, metric)
    charts = [
        reports.chart(daily["period"], daily[metric], "Daily trend", label, "line"),
        reports.chart(monthly["period"], monthly[metric], "Monthly trend", label),
        reports.chart(top["name"], top[metric], "Top 10 products", label, "barh"),
        reports.chart(share["category"], share[metric], "Category sales", label, "barh"),
    ]
    return render_template(
        "reports.html", start=start, end=end, metric=metric, charts=charts,
        kpi=reports.kpis(db, start, end), daily=daily.to_dict("records"),
        monthly=monthly.to_dict("records"), top=top.to_dict("records"),
        share=share.to_dict("records"), slow=reports.slow_moving(db).to_dict("records"))


@bp.route("/reports/<name>.csv")
@admin_required
def export(name):
    db = get_db()
    start, end = date_range()
    builders = {
        "daily": lambda: reports.period_report(reports.sales_frame(db, start, end), "D"),
        "monthly": lambda: reports.period_report(reports.sales_frame(db, start, end), "M"),
        "top_products": lambda: reports.top_products(reports.items_frame(db, start, end))
        .drop(columns="product_id"),
        "categories": lambda: reports.category_share(reports.items_frame(db, start, end)),
        "low_stock": lambda: reports.low_stock(db),
        "expiry": lambda: reports.expiring(db),
        "slow_moving": lambda: reports.slow_moving(db),
    }
    if name not in builders:
        abort(404)
    df = builders[name]()
    return csv_response(f"{name}.csv", list(df.columns), df.values.tolist())
