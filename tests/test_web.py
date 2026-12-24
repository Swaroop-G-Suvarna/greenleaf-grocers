import io

from app import models
from conftest import login


def test_login_success_and_failure(client):
    bad = client.post("/login", data={"username": "admin", "password": "nope"})
    assert b"Wrong username or password" in bad.data
    assert login(client, "admin").status_code == 302
    assert b"Dashboard" in client.get("/").data


def test_password_is_hashed(db):
    stored = db.execute("SELECT password_hash FROM users WHERE username='admin'").fetchone()[0]
    assert "admin123" not in stored


def test_pages_need_login(client):
    for url in ("/", "/billing", "/products", "/reports"):
        assert client.get(url).status_code == 302


def test_cashier_can_only_bill(client):
    login(client, "cashier")
    assert client.get("/billing").status_code == 200
    for url in ("/products", "/reports", "/suppliers", "/products/export.csv", "/reports/daily.csv"):
        assert client.get(url).status_code == 403


def test_cashier_cannot_read_another_users_bill(client, db, milk):
    sale_id = models.create_sale(db, 1, [(milk, 1)])
    login(client, "cashier")
    for suffix in ("", ".pdf", ".csv"):
        assert client.get(f"/bills/{sale_id}{suffix}").status_code == 403


def test_billing_through_the_web_and_downloads(client, db, milk):
    login(client, "cashier")
    response = client.post("/billing", data={"product_id": [str(milk)], "quantity": ["2"],
                                             "discount": "0"})
    assert response.status_code == 302
    url = response.headers["Location"]
    assert client.get(url).status_code == 200
    assert client.get(url + ".pdf").data.startswith(b"%PDF")
    assert b"Total,,,100.00" in client.get(url + ".csv").data
    assert models.get_product(db, milk)["stock_qty"] == 8


def test_bad_input_shows_message_instead_of_crashing(client, milk):
    login(client, "admin")
    over = client.post("/billing", data={"product_id": [str(milk)], "quantity": ["999"]})
    assert over.status_code == 200 and b"in stock" in over.data
    dates = client.get("/reports?start=banana&end=2026-13-45")
    assert dates.status_code == 200 and b"real date" in dates.data
    upload = client.post("/products/import", data={"file": (io.BytesIO(b"\xff\xfe\x00"), "x.csv")},
                         follow_redirects=True)
    assert b"not a readable" in upload.data


def test_every_admin_page_and_export_loads(client, db, milk):
    models.create_sale(db, 1, [(milk, 1)])
    login(client, "admin")
    urls = ["/", "/products", "/products/new", f"/products/{milk}/edit", "/suppliers",
            "/reports", "/reports?metric=quantity", "/products/export.csv"]
    urls += [f"/reports/{n}.csv" for n in ("daily", "monthly", "top_products", "categories",
                                           "low_stock", "expiry", "slow_moving")]
    for url in urls:
        assert client.get(url).status_code == 200, url


def test_reports_with_no_sales(client):
    login(client, "admin")
    assert client.get("/reports").status_code == 200


def test_post_without_csrf_token_is_rejected(app, client):
    app.config["CSRF_ENABLED"] = True
    assert login(client, "admin").status_code == 400
