from conduit.handlers import handle_ingest, handle_s3_event
from conduit.warehouse import connect, warehouse_counts


def _s3_event(*keys):
    return {
        "Records": [
            {"s3": {"bucket": {"name": "conduit-lake"}, "object": {"key": key}}}
            for key in keys
        ]
    }


def test_handle_s3_event_runs_pipeline(store, warehouse_path):
    result = handle_s3_event(
        _s3_event("raw/customers.csv", "raw/orders.csv"),
        store=store, warehouse_path=warehouse_path,
    )
    assert result["statusCode"] == 200
    assert result["body"]["runs"][0]["loaded_orders"] == 48
    conn = connect(warehouse_path)
    try:
        assert warehouse_counts(conn)["orders"] == 48
    finally:
        conn.close()


def test_handle_ingest_with_explicit_keys(store, warehouse_path):
    result = handle_ingest(
        {"customers_key": "raw/customers.csv", "orders_key": "raw/orders.csv"},
        store=store, warehouse_path=warehouse_path,
    )
    assert result["statusCode"] == 200
    assert result["body"]["balanced"] is True
    assert result["body"]["loaded_customers"] == 24
