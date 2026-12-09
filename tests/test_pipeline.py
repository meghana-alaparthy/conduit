from conduit.pipeline import run_pipeline
from conduit.storage import ObjectNotFoundError
from conduit.warehouse import connect, warehouse_counts, warehouse_revenue


def test_pipeline_loads_seed_data_and_balances(store, warehouse_path):
    report = run_pipeline(store, warehouse_path)
    assert report.source_customers == 24
    assert report.source_orders == 52
    assert report.loaded_customers == 24
    assert report.loaded_orders == 48
    assert report.rejected == 4
    assert report.reconciliation.balanced
    assert report.source_revenue == report.warehouse_revenue

    conn = connect(warehouse_path)
    try:
        counts = warehouse_counts(conn)
        assert counts["customers"] == 24
        assert counts["orders"] == 48
        assert counts["rejected"] == 4
        assert warehouse_revenue(conn) == report.warehouse_revenue
        # the four bad seed rows are recorded with their reasons
        fields = {r[0] for r in conn.execute("SELECT field FROM rejected_records")}
        assert {"quantity", "customer_id", "order_date", "order_id"} <= fields
    finally:
        conn.close()


def test_pipeline_is_idempotent(store, warehouse_path):
    first = run_pipeline(store, warehouse_path)
    second = run_pipeline(store, warehouse_path)
    assert second.loaded_orders == first.loaded_orders == 48
    assert second.reconciliation.balanced


def test_pipeline_writes_report_files_to_store(store, warehouse_path):
    report = run_pipeline(store, warehouse_path)
    assert store.exists(f"reports/{report.run_id}.json")
    assert store.exists(f"reports/{report.run_id}.md")
    assert b"Reconciliation report" in store.get(f"reports/{report.run_id}.md")


def test_pipeline_missing_source_file_raises(store, warehouse_path):
    try:
        run_pipeline(store, warehouse_path, orders_key="raw/nope.csv")
    except ObjectNotFoundError:
        return
    raise AssertionError("expected ObjectNotFoundError")
