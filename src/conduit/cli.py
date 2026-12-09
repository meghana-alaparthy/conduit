"""Conduit CLI.

Usage (from the repo root):

    python -m conduit.cli ingest --file data/seed/orders.csv --key raw/orders.csv
    python -m conduit.cli run
    python -m conduit.cli query revenue-by-region
    python -m conduit.cli query monthly-trends
    python -m conduit.cli query top-customers
    python -m conduit.cli query data-quality
    python -m conduit.cli report
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import queries
from .config import get_settings
from .pipeline import DEFAULT_CUSTOMERS_KEY, DEFAULT_ORDERS_KEY, run_pipeline
from .reconcile import reconcile as reconcile_warehouse
from .storage import LocalObjectStore
from .warehouse import apply_migrations, connect, warehouse_counts


def _store_and_warehouse():
    settings = get_settings()
    return LocalObjectStore(settings.lake_root), settings.warehouse_path


def cmd_ingest(args: argparse.Namespace) -> int:
    store, _ = _store_and_warehouse()
    data = Path(args.file).read_bytes()
    store.put(args.key, data)
    print(f"ingested {args.file} -> {args.key} ({len(data)} bytes)")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    store, warehouse_path = _store_and_warehouse()
    report = run_pipeline(
        store, warehouse_path,
        customers_key=args.customers_key, orders_key=args.orders_key,
    )
    print(json.dumps(report.to_dict(), indent=2))
    print(f"balanced: {report.reconciliation.balanced}")
    if report.reconciliation.mismatches:
        for mismatch in report.reconciliation.mismatches:
            print(f"  MISMATCH: {mismatch}")
        return 1
    return 0


def cmd_query(args: argparse.Namespace) -> int:
    _, warehouse_path = _store_and_warehouse()
    conn = connect(warehouse_path)
    try:
        apply_migrations(conn)
        if args.name == "revenue-by-region":
            result = queries.revenue_by_region(conn)
        elif args.name == "monthly-trends":
            result = queries.monthly_order_trends(conn)
        elif args.name == "top-customers":
            result = queries.top_customers(conn, limit=args.limit)
        elif args.name == "category-revenue":
            result = queries.category_revenue(conn)
        elif args.name == "data-quality":
            result = queries.data_quality_report(conn)
        else:  # pragma: no cover - argparse choices guard this
            raise ValueError(args.name)
    finally:
        conn.close()
    print(json.dumps(result, indent=2))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    _, warehouse_path = _store_and_warehouse()
    conn = connect(warehouse_path)
    try:
        apply_migrations(conn)
        counts = warehouse_counts(conn)
        quality = queries.data_quality_report(conn)
        print(f"warehouse: {counts['customers']} customers, "
              f"{counts['orders']} orders, {counts['rejected']} rejected rows")
        print(json.dumps(quality, indent=2))
    finally:
        conn.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="conduit", description="Conduit data pipeline CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser("ingest", help="copy a local file into object storage")
    ingest.add_argument("--file", required=True)
    ingest.add_argument("--key", required=True)
    ingest.set_defaults(func=cmd_ingest)

    run = sub.add_parser("run", help="run the full ETL pipeline")
    run.add_argument("--customers-key", default=DEFAULT_CUSTOMERS_KEY)
    run.add_argument("--orders-key", default=DEFAULT_ORDERS_KEY)
    run.set_defaults(func=cmd_run)

    query = sub.add_parser("query", help="run an analytical query over the warehouse")
    query.add_argument(
        "name",
        choices=["revenue-by-region", "monthly-trends", "top-customers",
                 "category-revenue", "data-quality"],
    )
    query.add_argument("--limit", type=int, default=10)
    query.set_defaults(func=cmd_query)

    report = sub.add_parser("report", help="print warehouse counts and data-quality summary")
    report.set_defaults(func=cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
