"""Data access and business rules. Nothing here depends on HTTP."""
import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from werkzeug.security import check_password_hash, generate_password_hash

from .utils import ValidationError, parse_date, parse_decimal, parse_int, to_paise

EXPIRY_WINDOW_DAYS = 15


# ---------- users ----------
def create_user(db, username, password, role):
    username = username.strip()
    if not username:
        raise ValidationError("Username is required.")
    if len(password) < 6:
        raise ValidationError("Password must be at least 6 characters.")
    if role not in ("admin", "cashier"):
        raise ValidationError("Role must be admin or cashier.")
    try:
        return db.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, generate_password_hash(password), role),
        ).lastrowid
    except sqlite3.IntegrityError:
        raise ValidationError("That username already exists.")


def authenticate(db, username, password):
    user = db.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None


# ---------- products ----------
def clean_product(data):
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "").strip()
    if not name or len(name) > 100:
        raise ValidationError("Name is required (up to 100 characters).")
    if not category or len(category) > 50:
        raise ValidationError("Category is required (up to 50 characters).")
    expiry = (data.get("expiry_date") or "").strip()
    supplier = str(data.get("supplier_id") or "").strip()
    return {
        "name": name,
        "category": category,
        "unit_price": to_paise(data.get("unit_price", ""), "Unit price"),
        "stock_qty": parse_int(data.get("stock_qty", ""), "Stock quantity"),
        "reorder_level": parse_int(data.get("reorder_level", ""), "Reorder level"),
        "expiry_date": parse_date(expiry, "Expiry date").isoformat() if expiry else None,
        "supplier_id": parse_int(supplier, "Supplier", 1, 10**12) if supplier else None,
    }


def save_product(db, data, product_id=None):
    p = clean_product(data)
    try:
        if product_id is None:
            columns = ", ".join(p)
            marks = ", ".join(f":{k}" for k in p)
            return db.execute(f"INSERT INTO products ({columns}) VALUES ({marks})", p).lastrowid
        sets = ", ".join(f"{k} = :{k}" for k in p)
        db.execute(f"UPDATE products SET {sets} WHERE product_id = :id", {**p, "id": product_id})
        return product_id
    except sqlite3.IntegrityError as exc:
        if "FOREIGN KEY" in str(exc):
            raise ValidationError("That supplier does not exist.")
        raise ValidationError(f"A product named '{p['name']}' already exists.")


def get_product(db, product_id):
    return db.execute(
        "SELECT * FROM products WHERE product_id = ? AND is_active = 1", (product_id,)
    ).fetchone()


def delete_product(db, product_id):
    """Soft delete, so old bills still show the product."""
    db.execute("UPDATE products SET is_active = 0 WHERE product_id = ?", (product_id,))


def search_products(db, text="", category="", status="", today=None):
    today = today or date.today()
    sql = "SELECT * FROM products WHERE is_active = 1"
    args = []
    if text:
        sql += " AND instr(lower(name), lower(?)) > 0"
        args.append(text)
    if category:
        sql += " AND category = ?"
        args.append(category)
    if status == "low":
        sql += " AND stock_qty <= reorder_level"
    elif status == "expiring":
        sql += " AND expiry_date <= ?"
        args.append((today + timedelta(days=EXPIRY_WINDOW_DAYS)).isoformat())
    return db.execute(sql + " ORDER BY name", args).fetchall()


def categories(db):
    return [r[0] for r in db.execute(
        "SELECT DISTINCT category FROM products WHERE is_active = 1 ORDER BY category")]


def import_products(db, rows):
    """All-or-nothing import. Rows matching an existing name update that product."""
    added = updated = 0
    errors = []
    db.execute("BEGIN IMMEDIATE")
    try:
        for line, row in enumerate(rows, start=2):
            name = (row.get("name") or "").strip()
            old = db.execute(
                "SELECT * FROM products WHERE is_active = 1 AND name = ?", (name,)).fetchone()
            if old:
                row = {**row, "supplier_id": old["supplier_id"]}
            else:
                row = {**row, "supplier_id": None}
            try:
                save_product(db, row, old["product_id"] if old else None)
            except ValidationError as exc:
                errors.append(f"Line {line}: {exc}")
                continue
            if old:
                updated += 1
            else:
                added += 1
        if errors:
            raise ValidationError("Nothing was imported. " + " ".join(errors[:5]))
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise
    return added, updated


# ---------- billing ----------
def create_sale(db, user_id, items, discount_percent="0", now=None):
    """Create a bill and deduct stock in one transaction.

    items is a list of (product_id, quantity) pairs. Returns the new sale_id.
    """
    now = now or datetime.now()
    percent = parse_decimal(discount_percent or "0", "Discount %", Decimal(0), Decimal(100))
    wanted = {}
    for product_id, quantity in items:
        pid = parse_int(product_id, "Product", 1, 10**12)
        wanted[pid] = wanted.get(pid, 0) + parse_int(quantity, "Quantity", 1)
    if not wanted:
        raise ValidationError("Add at least one item to the bill.")

    db.execute("BEGIN IMMEDIATE")  # lock out other writers while checking stock
    try:
        lines, subtotal = [], 0
        for pid, qty in wanted.items():
            product = get_product(db, pid)
            if product is None:
                raise ValidationError("One of the products no longer exists.")
            if product["expiry_date"] and product["expiry_date"] < now.date().isoformat():
                raise ValidationError(f"{product['name']} has expired and cannot be sold.")
            if qty > product["stock_qty"]:
                raise ValidationError(
                    f"Only {product['stock_qty']} of {product['name']} in stock.")
            lines.append((pid, qty, product["unit_price"]))
            subtotal += qty * product["unit_price"]
        discount = int((subtotal * percent / 100).quantize(Decimal("1"), ROUND_HALF_UP))
        sale_id = db.execute(
            "INSERT INTO sales (sale_date, sale_time, user_id, discount, total_amount)"
            " VALUES (?, ?, ?, ?, ?)",
            (now.date().isoformat(), now.strftime("%H:%M:%S"), user_id,
             discount, subtotal - discount),
        ).lastrowid
        for pid, qty, price in lines:
            db.execute(
                "INSERT INTO sale_items (sale_id, product_id, quantity, price)"
                " VALUES (?, ?, ?, ?)", (sale_id, pid, qty, price))
            db.execute(
                "UPDATE products SET stock_qty = stock_qty - ? WHERE product_id = ?", (qty, pid))
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise
    return sale_id


def get_sale(db, sale_id):
    sale = db.execute(
        "SELECT s.*, u.username FROM sales s JOIN users u USING (user_id) WHERE sale_id = ?",
        (sale_id,)).fetchone()
    if sale is None:
        return None, []
    items = db.execute(
        "SELECT p.name, i.quantity, i.price, i.quantity * i.price AS amount"
        " FROM sale_items i JOIN products p USING (product_id)"
        " WHERE sale_id = ? ORDER BY sale_item_id", (sale_id,)).fetchall()
    return sale, items
