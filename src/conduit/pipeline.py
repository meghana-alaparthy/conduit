"""Pipeline orchestration: extract -> validate -> transform -> load.

One run ingests a customers file and an orders file from object storage,
validates both, loads the valid rows into the warehouse, records the
rejected rows, and finishes with a reconciliation report.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import reconcile as reconcile_mod
from .extract import parse_records
from .reconcile import ReconciliationReport
from .storage import LocalObjectStore, ObjectStore
from .transform import transform_customer, transform_order
from .validate import validate_customers, validate_orders
from .warehouse import (
    apply_migrations,
    connect,
    load_customers,
    load_orders,
    record_rejected,
    record_run,
)

DEFAULT_CUSTOMERS_KEY = "raw/customers.csv"
DEFAULT_ORDERS_KEY = "raw/orders.csv"


@dataclass
class PipelineReport:
    run_id: str
    customers_key: str
    orders_key: str
    source_customers: int
    source_orders: int
    loaded_customers: int
    loaded_orders: int
    rejected: int
    source_revenue: float
    warehouse_revenue: float
    reconciliation: ReconciliationReport
    started_at: str

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "customers_key": self.customers_key,
            "orders_key": self.orders_key,
            "source_customers": self.source_customers,
            "source_orders": self.source_orders,
            "loaded_customers": self.loaded_customers,
            "loaded_orders": self.loaded_orders,
            "rejected": self.rejected,
            "source_revenue": self.source_revenue,
            "warehouse_revenue": self.warehouse_revenue,
            "balanced": self.reconciliation.balanced,
            "mismatches": self.reconciliation.mismatches,
            "started_at": self.started_at,
        }


def run_pipeline(
    store: ObjectStore,
    warehouse_path: str | Path,
    customers_key: str = DEFAULT_CUSTOMERS_KEY,
    orders_key: str = DEFAULT_ORDERS_KEY,
) -> PipelineReport:
    run_id = uuid.uuid4().hex[:12]
    started_at = datetime.now(timezone.utc).isoformat()

    conn = connect(warehouse_path)
    try:
        apply_migrations(conn)

        customer_rows = parse_records(customers_key, store.get(customers_key))
        customer_result = validate_customers(customer_rows)
        loaded_customers = load_customers(
            conn, [transform_customer(c) for c in customer_result.valid], customers_key
        )
        known_ids = {c.customer_id for c in customer_result.valid}
        for issue in customer_result.issues:
            record_rejected(conn, run_id, customers_key, issue.record_id, issue.field, issue.message)

        order_rows = parse_records(orders_key, store.get(orders_key))
        order_result = validate_orders(order_rows, known_ids)
        transformed = [transform_order(o) for o in order_result.valid]
        source_revenue = round(sum(o["line_total"] for o in transformed), 2)
        loaded_orders = load_orders(conn, transformed, orders_key)
        for issue in order_result.issues:
            record_rejected(conn, run_id, orders_key, issue.record_id, issue.field, issue.message)
        conn.commit()

        rejected_customers = customer_result.rejected_count
        rejected_orders = order_result.rejected_count
        reconciliation = reconcile_mod.reconcile(
            conn, run_id,
            source_customers=len(customer_rows),
            source_orders=len(order_rows),
            rejected_customers=rejected_customers,
            rejected_orders=rejected_orders,
            source_revenue=source_revenue,
        )
        summary = (
            f"{loaded_customers} customers, {loaded_orders} orders loaded, "
            f"{reconciliation.rejected} rejected, "
            f"balanced={reconciliation.balanced}"
        )
        record_run(conn, run_id, "succeeded", summary)
    finally:
        conn.close()

    report = PipelineReport(
        run_id=run_id,
        customers_key=customers_key,
        orders_key=orders_key,
        source_customers=len(customer_rows),
        source_orders=len(order_rows),
        loaded_customers=loaded_customers,
        loaded_orders=loaded_orders,
        rejected=reconciliation.rejected,
        source_revenue=source_revenue,
        warehouse_revenue=reconciliation.warehouse_revenue,
        reconciliation=reconciliation,
        started_at=started_at,
    )
    store.put(
        f"reports/{run_id}.json",
        json.dumps(report.to_dict(), indent=2).encode(),
    )
    store.put(f"reports/{run_id}.md", reconciliation.to_markdown().encode())
    return report
