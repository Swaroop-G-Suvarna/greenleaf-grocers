"""Application factory."""
import os
import secrets
from pathlib import Path

import click
from flask import Flask, abort, g, render_template, request, session

from . import database, models, utils


def _secret_key(instance):
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = instance / "secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text()


def create_app(config=None):
    app = Flask(__name__)
    instance = Path(app.instance_path)
    instance.mkdir(exist_ok=True)
    app.config.update(
        SECRET_KEY=_secret_key(instance),
        DATABASE=str(instance / "greenleaf.db"),
        MAX_CONTENT_LENGTH=1024 * 1024,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.config.update(config or {})
    database.init_db(app.config["DATABASE"])
    app.teardown_appcontext(database.close_db)
    app.jinja_env.filters["money"] = utils.money

    from .routes import auth, billing, products, reports
    for module in (auth, products, billing, reports):
        app.register_blueprint(module.bp)

    @app.before_request
    def load_user_and_check_csrf():
        g.user = None
        if "user_id" in session:
            g.user = database.get_db().execute(
                "SELECT * FROM users WHERE user_id = ?", (session["user_id"],)).fetchone()
        if request.method == "POST" and app.config.get("CSRF_ENABLED", True):
            sent = request.form.get("csrf_token", "")
            if not secrets.compare_digest(sent.encode(), session.get("csrf", "").encode()) or not sent:
                abort(400, "Your form expired. Go back, reload the page and try again.")

    @app.context_processor
    def csrf_token():
        def token():
            if "csrf" not in session:
                session["csrf"] = secrets.token_hex(16)
            return session["csrf"]
        return {"csrf_token": token}

    messages = {
        400: "The request could not be processed.",
        403: "You do not have permission to open this page.",
        404: "Page not found.",
        405: "That action is not allowed here.",
        413: "The file is too large (limit 1 MB).",
        500: "Something went wrong on our side. Please try again.",
    }

    def friendly_error(error):
        code = getattr(error, "code", 500)
        text = error.description if code == 400 else messages[code]
        return render_template("error.html", code=code, message=text), code

    for status in messages:
        app.register_error_handler(status, friendly_error)

    @app.cli.command("create-user")
    @click.argument("username")
    @click.argument("role", type=click.Choice(["admin", "cashier"]))
    @click.password_option()
    def create_user_command(username, role, password):
        try:
            models.create_user(database.get_db(), username, password, role)
        except utils.ValidationError as exc:
            raise click.ClickException(str(exc))
        click.echo(f"Created {role} '{username}'.")

    return app
