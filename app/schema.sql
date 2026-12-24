-- All money columns hold integer paise (1 rupee = 100) to avoid float rounding errors.
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('admin', 'cashier'))
);
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    phone       TEXT,
    email       TEXT
);
CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY,
    name          TEXT NOT NULL COLLATE NOCASE,
    category      TEXT NOT NULL,
    unit_price    INTEGER NOT NULL CHECK (unit_price > 0),
    stock_qty     INTEGER NOT NULL CHECK (stock_qty >= 0),
    reorder_level INTEGER NOT NULL CHECK (reorder_level >= 0),
    expiry_date   TEXT CHECK (expiry_date IS NULL OR date(expiry_date) IS expiry_date),
    supplier_id   INTEGER REFERENCES suppliers(supplier_id) ON DELETE SET NULL,
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_products_name ON products(name) WHERE is_active = 1;
CREATE TABLE IF NOT EXISTS sales (
    sale_id      INTEGER PRIMARY KEY,
    sale_date    TEXT NOT NULL CHECK (date(sale_date) IS sale_date),
    sale_time    TEXT NOT NULL,
    user_id      INTEGER NOT NULL REFERENCES users(user_id),
    discount     INTEGER NOT NULL DEFAULT 0 CHECK (discount >= 0),
    total_amount INTEGER NOT NULL CHECK (total_amount >= 0)
);
CREATE TABLE IF NOT EXISTS sale_items (
    sale_item_id INTEGER PRIMARY KEY,
    sale_id      INTEGER NOT NULL REFERENCES sales(sale_id) ON DELETE CASCADE,
    product_id   INTEGER NOT NULL REFERENCES products(product_id),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    price        INTEGER NOT NULL CHECK (price > 0)
);
CREATE INDEX IF NOT EXISTS ix_sales_date ON sales(sale_date);
CREATE INDEX IF NOT EXISTS ix_items_sale ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS ix_items_product ON sale_items(product_id);
