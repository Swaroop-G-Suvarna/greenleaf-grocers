from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from .. import models, reports
from ..database import get_db
from ..utils import login_required

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = models.authenticate(
            get_db(), request.form.get("username", ""), request.form.get("password", ""))
        if user:
            session.clear()
            session["user_id"] = user["user_id"]
            return redirect(url_for("auth.dashboard"))
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


@bp.route("/")
@login_required
def dashboard():
    from datetime import date
    db, today = get_db(), date.today()
    if g.user["role"] == "cashier":
        bills = db.execute(
            "SELECT * FROM sales WHERE user_id = ? AND sale_date = ? ORDER BY sale_id DESC",
            (g.user["user_id"], today.isoformat())).fetchall()
        return render_template("cashier.html", bills=bills, total=sum(b["total_amount"] for b in bills))
    return render_template(
        "dashboard.html",
        today=reports.kpis(db, today, today),
        month=reports.kpis(db, today.replace(day=1), today),
        low=reports.low_stock(db).to_dict("records"),
        expiry=reports.expiring(db).to_dict("records"),
    )
