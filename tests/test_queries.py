from conduit import queries
from conduit.warehouse import connect, warehouse_revenue


def test_revenue_by_region_sums_to_total(loaded):
    _, _, warehouse_path = loaded
    conn = connect(warehouse_path)
    try:
        rows = queries.revenue_by_region(conn)
        assert rows
        assert {r["region"] for r in rows} <= {"North", "South", "East", "West", "Central"}
        assert round(sum(r["revenue"] for r in rows), 2) == warehouse_revenue(conn)
        assert rows == sorted(rows, key=lambda r: r["revenue"], reverse=True)
    finally:
        conn.close()


def test_monthly_trends_cover_loaded_months(loaded):
    _, _, warehouse_path = loaded
    conn = connect(warehouse_path)
    try:
        rows = queries.monthly_order_trends(conn)
        assert rows
        assert sum(r["order_count"] for r in rows) == 48
        months = [(r["year"], r["month"]) for r in rows]
        assert months == sorted(months)
    finally:
        conn.close()


def test_top_customers_ranked(loaded):
    _, _, warehouse_path = loaded
    conn = connect(warehouse_path)
    try:
        rows = queries.top_customers(conn, limit=5)
        assert len(rows) == 5
        revenues = [r["lifetime_revenue"] for r in rows]
        assert revenues == sorted(revenues, reverse=True)
    finally:
        conn.close()


def test_data_quality_report_counts_rejected_rows(loaded):
    _, _, warehouse_path = loaded
    conn = connect(warehouse_path)
    try:
        report = queries.data_quality_report(conn)
        assert report["total_customers"] == 24
        assert report["total_orders"] == 48
        assert report["total_rejected"] == 4
        assert sum(r["rejected_count"] for r in report["rejected_by_field"]) == 4
    finally:
        conn.close()


def test_category_revenue(loaded):
    _, _, warehouse_path = loaded
    conn = connect(warehouse_path)
    try:
        rows = queries.category_revenue(conn)
        assert rows
        assert sum(r["order_count"] for r in rows) == 48
    finally:
        conn.close()
