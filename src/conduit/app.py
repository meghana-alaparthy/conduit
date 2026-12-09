"""FastAPI service over the Conduit pipeline and warehouse.

Run it with:  uvicorn conduit.app:app --reload
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from . import queries
from .config import get_settings
from .pipeline import run_pipeline
from .storage import LocalObjectStore, ObjectNotFoundError, ObjectStore
from .warehouse import apply_migrations, connect


class RunRequest(BaseModel):
    customers_key: str = "raw/customers.csv"
    orders_key: str = "raw/orders.csv"


class IngestRequest(BaseModel):
    key: str
    content: str  # raw CSV/JSON text


def create_app(
    store: ObjectStore | None = None,
    warehouse_path: str | Path | None = None,
) -> FastAPI:
    settings = get_settings()
    store = store or LocalObjectStore(settings.lake_root)
    warehouse_path = Path(warehouse_path or settings.warehouse_path)

    app = FastAPI(title="Conduit", description="AWS-style data integration platform")

    def _conn():
        conn = connect(warehouse_path)
        apply_migrations(conn)
        return conn

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/ingest", status_code=201)
    def ingest(body: IngestRequest) -> dict[str, Any]:
        store.put(body.key, body.content.encode())
        return {"key": body.key, "bytes": len(body.content.encode())}

    @app.post("/pipeline/run")
    def pipeline_run(body: RunRequest) -> dict[str, Any]:
        try:
            report = run_pipeline(
                store, warehouse_path,
                customers_key=body.customers_key, orders_key=body.orders_key,
            )
        except ObjectNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return report.to_dict()

    @app.get("/queries/revenue-by-region")
    def revenue_by_region() -> list[dict[str, Any]]:
        conn = _conn()
        try:
            return queries.revenue_by_region(conn)
        finally:
            conn.close()

    @app.get("/queries/monthly-trends")
    def monthly_trends() -> list[dict[str, Any]]:
        conn = _conn()
        try:
            return queries.monthly_order_trends(conn)
        finally:
            conn.close()

    @app.get("/queries/top-customers")
    def top_customers(limit: int = 10) -> list[dict[str, Any]]:
        conn = _conn()
        try:
            return queries.top_customers(conn, limit=limit)
        finally:
            conn.close()

    @app.get("/queries/data-quality")
    def data_quality() -> dict[str, Any]:
        conn = _conn()
        try:
            return queries.data_quality_report(conn)
        finally:
            conn.close()

    return app


app = create_app()
