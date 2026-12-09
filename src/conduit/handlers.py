"""Lambda-style handlers: entry points for S3-style events.

In AWS these would be wired to S3 ObjectCreated notifications. Each
handler takes the usual ``(event, context)`` shape, reads the object
key(s) from the event, and runs the pipeline. No AWS SDK is needed here —
the store and warehouse are injected, defaulting to the local backends.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import get_settings
from .pipeline import DEFAULT_CUSTOMERS_KEY, DEFAULT_ORDERS_KEY, PipelineReport, run_pipeline
from .storage import LocalObjectStore, ObjectStore


def _event_keys(event: dict[str, Any]) -> list[str]:
    keys: list[str] = []
    for record in event.get("Records", []):
        key = record.get("s3", {}).get("object", {}).get("key", "")
        if key:
            keys.append(key)
    return keys


def handle_s3_event(
    event: dict[str, Any],
    context: Any = None,
    store: ObjectStore | None = None,
    warehouse_path: str | Path | None = None,
) -> dict[str, Any]:
    """Process an S3 ObjectCreated-style event.

    Any uploaded ``*orders*`` key triggers a full pipeline run using the
    default customers key (or the customers key from the same event).
    Returns a Lambda-style ``{"statusCode": ..., "body": ...}`` dict.
    """
    settings = get_settings()
    store = store or LocalObjectStore(settings.lake_root)
    warehouse_path = warehouse_path or settings.warehouse_path

    keys = _event_keys(event)
    customers_key = next((k for k in keys if "customer" in k), DEFAULT_CUSTOMERS_KEY)
    orders_keys = [k for k in keys if "order" in k] or [DEFAULT_ORDERS_KEY]

    reports: list[dict[str, Any]] = []
    for orders_key in orders_keys:
        report: PipelineReport = run_pipeline(
            store, warehouse_path,
            customers_key=customers_key, orders_key=orders_key,
        )
        reports.append(report.to_dict())

    return {
        "statusCode": 200,
        "body": {
            "processed_keys": keys,
            "runs": reports,
        },
    }


def handle_ingest(
    event: dict[str, Any],
    context: Any = None,
    store: ObjectStore | None = None,
    warehouse_path: str | Path | None = None,
) -> dict[str, Any]:
    """Direct-invoke handler: ``{"customers_key": ..., "orders_key": ...}``."""
    settings = get_settings()
    store = store or LocalObjectStore(settings.lake_root)
    warehouse_path = warehouse_path or settings.warehouse_path
    report = run_pipeline(
        store,
        warehouse_path,
        customers_key=event.get("customers_key", DEFAULT_CUSTOMERS_KEY),
        orders_key=event.get("orders_key", DEFAULT_ORDERS_KEY),
    )
    return {"statusCode": 200, "body": report.to_dict()}
