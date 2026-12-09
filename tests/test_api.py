from fastapi.testclient import TestClient

from conduit.app import create_app


def test_health_and_query_endpoints(store, warehouse_path):
    client = TestClient(create_app(store=store, warehouse_path=warehouse_path))
    assert client.get("/health").json() == {"status": "ok"}

    run = client.post(
        "/pipeline/run",
        json={"customers_key": "raw/customers.csv", "orders_key": "raw/orders.csv"},
    )
    assert run.status_code == 200
    assert run.json()["loaded_orders"] == 48

    by_region = client.get("/queries/revenue-by-region")
    assert by_region.status_code == 200
    assert sum(r["order_count"] for r in by_region.json()) == 48

    quality = client.get("/queries/data-quality")
    assert quality.json()["total_rejected"] == 4

    trends = client.get("/queries/monthly-trends")
    assert sum(r["order_count"] for r in trends.json()) == 48


def test_pipeline_run_missing_file_returns_404(store, warehouse_path):
    client = TestClient(create_app(store=store, warehouse_path=warehouse_path))
    response = client.post(
        "/pipeline/run",
        json={"customers_key": "raw/customers.csv", "orders_key": "raw/nope.csv"},
    )
    assert response.status_code == 404


def test_ingest_endpoint_stores_object(store, warehouse_path):
    client = TestClient(create_app(store=store, warehouse_path=warehouse_path))
    response = client.post(
        "/ingest", json={"key": "raw/notes.csv", "content": "a,b\n1,2\n"}
    )
    assert response.status_code == 201
    assert store.exists("raw/notes.csv")
