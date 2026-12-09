"""Reconciliation: prove the warehouse matches what was ingested.

Compares source counts and revenue totals against the warehouse, checks
for orphan orders (no matching customer) and duplicate order ids, and
renders a short Markdown report.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field


@dataclass
class ReconciliationReport:
    run_id: str
    source_customers: int
    source_orders: int
    loaded_customers: int
    loaded_orders: int
    rejected: int
    source_revenue: float
    warehouse_revenue: float
    orphan_orders: int
    duplicate_order_ids: int
    mismatches: list[str] = field(default_factory=list)

    @property
    def balanced(self) -> bool:
        return not self.mismatches

    def to_markdown(self) -> str:
        lines = [
            f"# Reconciliation report — run {self.run_id}",
            "",
            "| Check | Source | Warehouse | Status |",
            "| --- | ---: | ---: | --- |",
            f"| Customers | {self.source_customers} | {self.loaded_customers} | "
            f"{'OK' if self.source_customers - self.rejected_customers() == self.loaded_customers else 'see notes'} |",
            f"| Orders | {self.source_orders} | {self.loaded_orders} | "
            f"{'OK' if self.source_orders - self.rejected_orders() == self.loaded_orders else 'see notes'} |",
            f"| Revenue | ${self.source_revenue:,.2f} | ${self.warehouse_revenue:,.2f} | "
            f"{'OK' if abs(self.source_revenue - self.warehouse_revenue) < 0.01 else 'MISMATCH'} |",
            f"| Orphan orders | — | {self.orphan_orders} | "
            f"{'OK' if self.orphan_orders == 0 else 'MISMATCH'} |",
            f"| Duplicate order ids | — | {self.duplicate_order_ids} | "
            f"{'OK' if self.duplicate_order_ids == 0 else 'MISMATCH'} |",
            "",
        ]
        if self.mismatches:
            lines.append("## Mismatches")
            lines.extend(f"- {m}" for m in self.mismatches)
        else:
            lines.append("All checks balanced.")
        return "\n".join(lines) + "\n"

    # Rejected rows are tracked per file by the pipeline; the counts below
    # are filled in by reconcile() so the table above stays honest.
    def rejected_customers(self) -> int:
        return self._rejected_customers

    def rejected_orders(self) -> int:
        return self._rejected_orders

    _rejected_customers: int = 0
    _rejected_orders: int = 0


def reconcile(
    conn: sqlite3.Connection,
    run_id: str,
    source_customers: int,
    source_orders: int,
    rejected_customers: int,
    rejected_orders: int,
    source_revenue: float,
) -> ReconciliationReport:
    counts = {
        row[0]: row[1]
        for row in conn.execute(
            "SELECT 'customers', COUNT(*) FROM dim_customers "
            "UNION ALL SELECT 'orders', COUNT(*) FROM fact_orders"
        )
    }
    warehouse_revenue = conn.execute(
        "SELECT COALESCE(SUM(line_total), 0) FROM fact_orders"
    ).fetchone()[0]
    orphan_orders = conn.execute(
        "SELECT COUNT(*) FROM fact_orders o "
        "LEFT JOIN dim_customers c ON c.customer_id = o.customer_id "
        "WHERE c.customer_id IS NULL"
    ).fetchone()[0]
    duplicate_order_ids = conn.execute(
        "SELECT COUNT(*) FROM (SELECT order_id FROM fact_orders "
        "GROUP BY order_id HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    rejected = conn.execute(
        "SELECT COUNT(*) FROM rejected_records WHERE run_id = ?", (run_id,)
    ).fetchone()[0]

    mismatches: list[str] = []
    if source_customers - rejected_customers != counts["customers"]:
        mismatches.append(
            f"customer count: source {source_customers} minus {rejected_customers} "
            f"rejected != warehouse {counts['customers']}"
        )
    if source_orders - rejected_orders != counts["orders"]:
        mismatches.append(
            f"order count: source {source_orders} minus {rejected_orders} "
            f"rejected != warehouse {counts['orders']}"
        )
    if abs(source_revenue - float(warehouse_revenue)) >= 0.01:
        mismatches.append(
            f"revenue: source ${source_revenue:,.2f} != "
            f"warehouse ${float(warehouse_revenue):,.2f}"
        )
    if orphan_orders:
        mismatches.append(f"{orphan_orders} orphan order(s) with no customer")
    if duplicate_order_ids:
        mismatches.append(f"{duplicate_order_ids} duplicate order id(s) in warehouse")

    report = ReconciliationReport(
        run_id=run_id,
        source_customers=source_customers,
        source_orders=source_orders,
        loaded_customers=counts["customers"],
        loaded_orders=counts["orders"],
        rejected=rejected,
        source_revenue=round(source_revenue, 2),
        warehouse_revenue=round(float(warehouse_revenue), 2),
        orphan_orders=orphan_orders,
        duplicate_order_ids=duplicate_order_ids,
        mismatches=mismatches,
    )
    report._rejected_customers = rejected_customers
    report._rejected_orders = rejected_orders
    return report
