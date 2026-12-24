import io
from datetime import date
from xml.sax.saxutils import escape

from flask import (Blueprint, abort, flash, g, redirect, render_template, request, send_file,
                   url_for)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .. import models
from ..database import get_db
from ..utils import ValidationError, csv_response, login_required, money

bp = Blueprint("billing", __name__)


@bp.route("/billing", methods=["GET", "POST"])
@login_required
def new():
    db = get_db()
    rows, discount = [("", "1")], "0"
    if request.method == "POST":
        discount = request.form.get("discount", "0")
        rows = list(zip(request.form.getlist("product_id"), request.form.getlist("quantity")))
        try:
            sale_id = models.create_sale(
                db, g.user["user_id"], [r for r in rows if r[0]], discount)
            flash("Bill saved and stock updated.", "ok")
            return redirect(url_for("billing.receipt", sale_id=sale_id))
        except ValidationError as exc:
            flash(str(exc), "error")
    today = date.today().isoformat()
    products = [p for p in models.search_products(db)
                if p["stock_qty"] > 0 and (not p["expiry_date"] or p["expiry_date"] >= today)]
    return render_template("billing.html", products=products, rows=rows or [("", "1")],
                           discount=discount)


def _load(sale_id):
    """Admins see every bill. Cashiers see only their own."""
    sale, items = models.get_sale(get_db(), sale_id)
    if sale is None:
        abort(404)
    if g.user["role"] != "admin" and sale["user_id"] != g.user["user_id"]:
        abort(403)
    return sale, items


@bp.route("/bills/<int:sale_id>")
@login_required
def receipt(sale_id):
    sale, items = _load(sale_id)
    return render_template("receipt.html", sale=sale, items=items)


@bp.route("/bills/<int:sale_id>.csv")
@login_required
def bill_csv(sale_id):
    sale, items = _load(sale_id)
    rows = [[i["name"], i["quantity"], f"{i['price'] / 100:.2f}", f"{i['amount'] / 100:.2f}"]
            for i in items]
    rows += [["Discount", "", "", f"{sale['discount'] / 100:.2f}"],
             ["Total", "", "", f"{sale['total_amount'] / 100:.2f}"]]
    return csv_response(f"bill_{sale_id}.csv", ["item", "quantity", "price", "amount"], rows)


@bp.route("/bills/<int:sale_id>.pdf")
@login_required
def bill_pdf(sale_id):
    sale, items = _load(sale_id)
    styles = getSampleStyleSheet()
    data = [["Item", "Qty", "Price (Rs.)", "Amount (Rs.)"]]
    data += [[Paragraph(escape(i["name"]), styles["BodyText"]), i["quantity"],
              money(i["price"]), money(i["amount"])] for i in items]
    data += [["Discount", "", "", money(sale["discount"])],
             ["Total", "", "", money(sale["total_amount"])]]
    table = Table(data, colWidths=[230, 50, 90, 90], repeatRows=1)
    table.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, 0), 1, colors.black),
        ("LINEABOVE", (0, -2), (-1, -2), 0.5, colors.grey),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, title=f"Bill {sale_id}").build([
        Paragraph("GreenLeaf Grocers", styles["Title"]),
        Paragraph(escape(f"Bill #{sale_id} | {sale['sale_date']} {sale['sale_time']} | "
                         f"Cashier: {sale['username']}"), styles["Normal"]),
        Spacer(1, 12), table])
    buffer.seek(0)
    return send_file(buffer, mimetype="application/pdf", as_attachment=True,
                     download_name=f"bill_{sale_id}.pdf")
