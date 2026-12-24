"""Validation, money formatting, CSV and access-control helpers."""
import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from functools import wraps

from flask import Response, abort, g, redirect, url_for


class ValidationError(ValueError):
    """Bad user input. The message is safe to show to the user."""


def parse_int(value, field, minimum=0, maximum=1_000_000):
    try:
        number = int(str(value).strip())
    except ValueError:
        raise ValidationError(f"{field} must be a whole number.")
    if not minimum <= number <= maximum:
        raise ValidationError(f"{field} must be between {minimum} and {maximum}.")
    return number


def parse_decimal(value, field, minimum, maximum):
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        raise ValidationError(f"{field} must be a number.")
    if not number.is_finite() or not minimum <= number <= maximum:
        raise ValidationError(f"{field} must be between {minimum} and {maximum}.")
    return number


def to_paise(value, field="Price"):
    number = parse_decimal(value, field, Decimal("0.01"), Decimal("1000000"))
    return int((number * 100).quantize(Decimal("1"), ROUND_HALF_UP))


def parse_date(value, field="Date"):
    text = str(value).strip()
    try:
        parsed = date.fromisoformat(text)
    except ValueError:
        parsed = None
    if parsed is None or parsed.isoformat() != text:
        raise ValidationError(f"{field} must be a real date in YYYY-MM-DD format.")
    return parsed


def money(paise):
    return f"{paise / 100:,.2f}"


def csv_safe(value):
    """Stop spreadsheet programs from running a text cell as a formula."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def csv_response(filename, header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    writer.writerows([[csv_safe(v) for v in row] for row in rows])
    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped
