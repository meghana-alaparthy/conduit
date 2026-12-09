"""Analytical queries over the warehouse (BigQuery-style SQL).

Each function takes a connection and returns plain dicts, so the same
queries serve the CLI, the API, and the reconciliation report.
"""

from __future__ import annotations

import sqlite3


def _rows(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    return [dict(row) for row in conn.execute(sql, params)]


def revenue_by_region(conn: sqlite3.Connection) -> list[dict]:
    return _rows(
        conn,
        "SELECT region, COUNT(*) AS order_count, "
        "ROUND(SUM(line_total), 2) AS revenue, "
        "ROUND(AVG(line_total), 2) AS avg_order_value "
        "FROM fact_orders GROUP BY region ORDER BY revenue DESC",
    )


def monthly_order_trends(conn: sqlite3.Connection) -> list[dict]:
    return _rows(
        conn,
        "SELECT order_year AS year, order_month AS month, "
        "COUNT(*) AS order_count, ROUND(SUM(line_total), 2) AS revenue "
        "FROM fact_orders GROUP BY order_year, order_month "
        "ORDER BY order_year, order_month",
    )


def top_customers(conn: sqlite3.Connection, limit: int = 10) -> list[dict]:
    return _rows(
        conn,
        "SELECT c.customer_id, c.name, c.region, "
        "COUNT(o.order_id) AS order_count, "
        "ROUND(SUM(o.line_total), 2) AS lifetime_revenue "
        "FROM dim_customers c JOIN fact_orders o ON o.customer_id = c.customer_id "
        "GROUP BY c.customer_id, c.name, c.region "
        "ORDER BY lifetime_revenue DESC LIMIT ?",
        (limit,),
    )


def category_revenue(conn: sqlite3.Connection) -> list[dict]:
    return _rows(
        conn,
        "SELECT category, COUNT(*) AS order_count, "
        "ROUND(SUM(line_total), 2) AS revenue "
        "FROM fact_orders GROUP BY category ORDER BY revenue DESC",
    )


def data_quality_report(conn: sqlite3.Connection) -> dict:
    by_field = _rows(
        conn,
        "SELECT source_file, field, COUNT(*) AS rejected_count "
        "FROM rejected_records GROUP BY source_file, field "
        "ORDER BY rejected_count DESC",
    )
    total_rejected = conn.execute("SELECT COUNT(*) FROM rejected_records").fetchone()[0]
    total_orders = conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
    total_customers = conn.execute("SELECT COUNT(*) FROM dim_customers").fetchone()[0]
    return {
        "total_customers": total_customers,
        "total_orders": total_orders,
        "total_rejected": total_rejected,
        "rejected_by_field": by_field,
    }
