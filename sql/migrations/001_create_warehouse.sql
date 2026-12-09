-- 001: initial warehouse schema (SQLite + PostgreSQL compatible)
CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    region TEXT NOT NULL,
    segment TEXT NOT NULL,
    signup_date TEXT NOT NULL,
    source_file TEXT NOT NULL,
    loaded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES dim_customers (customer_id),
    order_date TEXT NOT NULL,
    order_year INTEGER NOT NULL,
    order_month INTEGER NOT NULL,
    region TEXT NOT NULL,
    channel TEXT NOT NULL,
    category TEXT NOT NULL,
    product TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    line_total REAL NOT NULL,
    source_file TEXT NOT NULL,
    loaded_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_fact_orders_customer ON fact_orders (customer_id);
CREATE INDEX IF NOT EXISTS idx_fact_orders_date ON fact_orders (order_date);
CREATE INDEX IF NOT EXISTS idx_fact_orders_region ON fact_orders (region);

CREATE TABLE IF NOT EXISTS rejected_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    source_file TEXT NOT NULL,
    record_id TEXT NOT NULL,
    field TEXT NOT NULL,
    message TEXT NOT NULL,
    rejected_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    summary TEXT NOT NULL,
    started_at TEXT NOT NULL
);
