# GreenLeaf Grocers: Inventory & Sales Management

A Flask + SQLite web app for products, stock, billing and sales analytics.

## Setup

Needs Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed_data.py              # 60 products and about 900 bills; --reset to start over
python run.py                    # open http://127.0.0.1:5000
```

| Demo login | Password | Can do |
|---|---|---|
| admin | admin123 | Everything |
| cashier | cashier123 | Billing and their own bills |

These passwords are for demonstration only. For real use, skip the seed script and create accounts with
`flask --app run create-user <name> admin`.

## Features

- Role-based login with hashed passwords and CSRF protection
- Add, edit, delete, search and filter products; suppliers
- Multi-item billing with discount and automatic stock deduction; PDF, CSV and print
- Low-stock and near-expiry (15 days) alerts
- CSV product import (all-or-nothing) and report export
- Daily, monthly, top-10, category and slow-moving reports with a date range and revenue/quantity toggle

## CSV import format

```csv
name,category,unit_price,stock_qty,reorder_level,expiry_date
Honey 250g,Grains,150.00,40,10,2027-06-30
```

A row whose name matches an existing product **replaces** its values, including stock. `expiry_date` may be blank.

## Layout

```
app/
  models.py      business rules (billing, products, users)
  reports.py     pandas analysis and matplotlib charts
  routes/        auth, products, billing, reports
  database.py    SQLite connection; schema.sql
  utils.py       validation, CSV, access control
tests/           pytest suite (temporary database per test)
docs/            ER diagram, project report, test report, screenshots
```

## Tests

```bash
python -m pytest
```

## Screenshots

| Login | Dashboard |
|---|---|
| ![Login](docs/screenshots/login.png) | ![Dashboard](docs/screenshots/dashboard.png) |
| **Products** | **Billing** |
| ![Products](docs/screenshots/products.png) | ![Billing](docs/screenshots/billing.png) |
| **Receipt** | **Reports** |
| ![Receipt](docs/screenshots/receipt.png) | ![Reports](docs/screenshots/reports.png) |
