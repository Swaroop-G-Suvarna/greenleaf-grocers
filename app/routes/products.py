import csv
import io

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import models
from ..database import get_db
from ..utils import ValidationError, admin_required, csv_response

bp = Blueprint("products", __name__)

CSV_COLUMNS = ["name", "category", "unit_price", "stock_qty", "reorder_level", "expiry_date"]


@bp.route("/products")
@admin_required
def index():
    db = get_db()
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    status = request.args.get("status", "")
    return render_template(
        "products.html", products=models.search_products(db, q, category, status),
        categories=models.categories(db), q=q, category=category, status=status)


@bp.route("/products/new", methods=["GET", "POST"])
@bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(product_id=None):
    db = get_db()
    product = None
    if product_id is not None:
        product = models.get_product(db, product_id) or abort(404)
    if request.method == "POST":
        try:
            models.save_product(db, request.form, product_id)
            flash("Product saved.", "ok")
            return redirect(url_for("products.index"))
        except ValidationError as exc:
            flash(str(exc), "error")
        values = request.form
    elif product:
        values = {**dict(product), "unit_price": f"{product['unit_price'] / 100:.2f}"}
    else:
        values = {}
    suppliers = db.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
    return render_template("product_form.html", values=values, suppliers=suppliers,
                           product_id=product_id, categories=models.categories(db))


@bp.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def delete(product_id):
    models.delete_product(get_db(), product_id)
    flash("Product deleted.", "ok")
    return redirect(url_for("products.index"))


@bp.route("/products/import", methods=["POST"])
@admin_required
def import_csv():
    upload = request.files.get("file")
    try:
        if not upload or not upload.filename:
            raise ValidationError("Choose a CSV file first.")
        try:
            reader = csv.DictReader(io.StringIO(upload.read().decode("utf-8-sig"), newline=""))
            missing = set(CSV_COLUMNS) - set(reader.fieldnames or [])
            if missing:
                raise ValidationError("Missing columns: " + ", ".join(sorted(missing)))
            rows = list(reader)
        except (UnicodeDecodeError, csv.Error):
            raise ValidationError("That file is not a readable UTF-8 CSV.")
        added, updated = models.import_products(get_db(), rows)
        flash(f"Imported: {added} added, {updated} updated.", "ok")
    except ValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("products.index"))


@bp.route("/products/export.csv")
@admin_required
def export_csv():
    rows = [[p["name"], p["category"], f"{p['unit_price'] / 100:.2f}", p["stock_qty"],
             p["reorder_level"], p["expiry_date"] or ""]
            for p in models.search_products(get_db())]
    return csv_response("products.csv", CSV_COLUMNS, rows)


@bp.route("/suppliers", methods=["GET", "POST"])
@admin_required
def suppliers():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Supplier name is required.", "error")
        elif db.execute("SELECT 1 FROM suppliers WHERE name = ?", (name,)).fetchone():
            flash("That supplier already exists.", "error")
        else:
            db.execute("INSERT INTO suppliers (name, phone, email) VALUES (?, ?, ?)",
                       (name, request.form.get("phone", "").strip(),
                        request.form.get("email", "").strip()))
            flash("Supplier added.", "ok")
            return redirect(url_for("products.suppliers"))
    rows = db.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
    return render_template("suppliers.html", suppliers=rows)
