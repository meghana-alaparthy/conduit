"""Load stage: warehouse schema, migrations, and loading.

The warehouse is SQLite here so the whole project runs offline, but the
SQL is standard (no SQLite-only syntax) and the schema files under
``sql/migrations/`` apply unchanged to PostgreSQL. BigQuery-style
analytical queries live in ``sql/queries/`` and ``queries.py``.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "sql" / "migrations"


def connect(warehouse_path: str | Path) -> sqlite3.Connection:
    path = Path(warehouse_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migration_files() -> list[Path]:
    return sorted(MIGRATIONS_DIR.glob("*.sql"))


def apply_migrations(conn: sqlite3.Connection) -> list[int]:
    """Apply pending migrations in filename order; return versions applied."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations "
        "(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
    )
    applied = {row[0] for row in conn.execute("SELECT version FROM schema_migrations")}
    newly_applied: list[int] = []
    for path in _migration_files():
        version = int(path.stem.split("_", 1)[0])
        if version in applied:
            continue
        conn.executescript(path.read_text())
        conn.execute(
            "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
            (version, datetime.now(timezone.utc).isoformat()),
        )
        newly_applied.append(version)
    conn.commit()
    return newly_applied


def load_customers(conn: sqlite3.Connection, customers: list[dict], source_file: str) -> int:
    now = datetime.now(timezone.utc).isoformat()
    rows = [
        (
            c["customer_id"], c["name"], c["email"], c["region"],
            c["segment"], c["signup_date"], source_file, now,
        )
        for c in customers
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO dim_customers "
        "(customer_id, name, email, region, segment, signup_date, source_file, loaded_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    return len(rows)


def load_orders(conn: sqlite3.Connection, orders: list[dict], source_file: str) -> int:
    now = datetime.now(timezone.utc).isoformat()
    rows = [
        (
            o["order_id"], o["customer_id"], o["order_date"], o["order_year"],
            o["order_month"], o["region"], o["channel"], o["category"],
            o["product"], o["quantity"], o["unit_price"], o["line_total"],
            source_file, now,
        )
        for o in orders
    ]
    conn.executemany(
        "INSERT OR REPLACE INTO fact_orders "
        "(order_id, customer_id, order_date, order_year, order_month, region, "
        " channel, category, product, quantity, unit_price, line_total, "
        " source_file, loaded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    return len(rows)


def record_rejected(
    conn: sqlite3.Connection, run_id: str, source_file: str,
    record_id: str, field: str, message: str,
) -> None:
    conn.execute(
        "INSERT INTO rejected_records (run_id, source_file, record_id, field, message) "
        "VALUES (?, ?, ?, ?, ?)",
        (run_id, source_file, record_id, field, message),
    )


def record_run(conn: sqlite3.Connection, run_id: str, status: str, summary: str) -> None:
    conn.execute(
        "INSERT INTO pipeline_runs (run_id, status, summary, started_at) VALUES (?, ?, ?, ?)",
        (run_id, status, summary, datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()


def warehouse_counts(conn: sqlite3.Connection) -> dict[str, int]:
    return {
        "customers": conn.execute("SELECT COUNT(*) FROM dim_customers").fetchone()[0],
        "orders": conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0],
        "rejected": conn.execute("SELECT COUNT(*) FROM rejected_records").fetchone()[0],
        "runs": conn.execute("SELECT COUNT(*) FROM pipeline_runs").fetchone()[0],
    }


def warehouse_revenue(conn: sqlite3.Connection) -> float:
    row = conn.execute("SELECT COALESCE(SUM(line_total), 0) FROM fact_orders").fetchone()
    return round(float(row[0]), 2)
