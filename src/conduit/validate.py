"""Validate stage: data-quality rules for customers and orders.

Every rule returns a human-readable issue instead of raising, so one bad
row never blocks the rest of a file. Issues are recorded in the warehouse
``rejected_records`` table and surfaced in the reconciliation report.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .models import Customer, Order

ALLOWED_REGIONS = {"North", "South", "East", "West", "Central"}
ALLOWED_CHANNELS = {"Online", "Store", "Phone"}
ALLOWED_SEGMENTS = {"Consumer", "Business", "Enterprise"}

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class ValidationIssue:
    record_id: str
    field: str
    message: str


@dataclass
class ValidationResult:
    valid: list = field(default_factory=list)
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def rejected_count(self) -> int:
        return len({i.record_id for i in self.issues})


def _valid_date(value: str) -> bool:
    try:
        year, month, day = (int(p) for p in value.split("-"))
        date(year, month, day)
        return True
    except (ValueError, AttributeError):
        return False


def validate_customer(row: dict[str, str]) -> list[ValidationIssue]:
    record_id = row.get("customer_id", "") or "<missing id>"
    issues: list[ValidationIssue] = []
    if not row.get("customer_id"):
        issues.append(ValidationIssue(record_id, "customer_id", "customer_id is required"))
    if not row.get("name"):
        issues.append(ValidationIssue(record_id, "name", "name is required"))
    if not _EMAIL_RE.match(row.get("email", "")):
        issues.append(ValidationIssue(record_id, "email", f"invalid email: {row.get('email', '')!r}"))
    if row.get("region") not in ALLOWED_REGIONS:
        issues.append(
            ValidationIssue(record_id, "region", f"unknown region: {row.get('region', '')!r}")
        )
    if row.get("segment") not in ALLOWED_SEGMENTS:
        issues.append(
            ValidationIssue(record_id, "segment", f"unknown segment: {row.get('segment', '')!r}")
        )
    if not _valid_date(row.get("signup_date", "")):
        issues.append(
            ValidationIssue(record_id, "signup_date", f"invalid date: {row.get('signup_date', '')!r}")
        )
    return issues


def validate_customers(rows: list[dict[str, str]]) -> ValidationResult:
    result = ValidationResult()
    seen: set[str] = set()
    for row in rows:
        issues = validate_customer(row)
        cid = row.get("customer_id", "")
        if cid in seen:
            issues.append(ValidationIssue(cid, "customer_id", f"duplicate customer_id: {cid!r}"))
        seen.add(cid)
        if issues:
            result.issues.extend(issues)
        else:
            result.valid.append(Customer.from_row(row))
    return result


def validate_order(
    row: dict[str, str],
    known_customer_ids: set[str],
    seen_order_ids: set[str],
) -> list[ValidationIssue]:
    record_id = row.get("order_id", "") or "<missing id>"
    issues: list[ValidationIssue] = []
    if not row.get("order_id"):
        issues.append(ValidationIssue(record_id, "order_id", "order_id is required"))
    elif row["order_id"] in seen_order_ids:
        issues.append(
            ValidationIssue(record_id, "order_id", f"duplicate order_id: {row['order_id']!r}")
        )
    if not row.get("customer_id"):
        issues.append(ValidationIssue(record_id, "customer_id", "customer_id is required"))
    elif row["customer_id"] not in known_customer_ids:
        issues.append(
            ValidationIssue(
                record_id, "customer_id", f"unknown customer_id: {row['customer_id']!r}"
            )
        )
    if not _valid_date(row.get("order_date", "")):
        issues.append(
            ValidationIssue(record_id, "order_date", f"invalid date: {row.get('order_date', '')!r}")
        )
    if row.get("region") not in ALLOWED_REGIONS:
        issues.append(
            ValidationIssue(record_id, "region", f"unknown region: {row.get('region', '')!r}")
        )
    if row.get("channel") not in ALLOWED_CHANNELS:
        issues.append(
            ValidationIssue(record_id, "channel", f"unknown channel: {row.get('channel', '')!r}")
        )
    try:
        quantity = int(row.get("quantity", ""))
        if quantity <= 0:
            issues.append(
                ValidationIssue(record_id, "quantity", f"quantity must be positive, got {quantity}")
            )
    except (ValueError, TypeError):
        issues.append(
            ValidationIssue(record_id, "quantity", f"quantity is not an integer: {row.get('quantity', '')!r}")
        )
    try:
        unit_price = float(row.get("unit_price", ""))
        if unit_price <= 0:
            issues.append(
                ValidationIssue(record_id, "unit_price", f"unit_price must be positive, got {unit_price}")
            )
    except (ValueError, TypeError):
        issues.append(
            ValidationIssue(record_id, "unit_price", f"unit_price is not a number: {row.get('unit_price', '')!r}")
        )
    return issues


def validate_orders(
    rows: list[dict[str, str]], known_customer_ids: set[str]
) -> ValidationResult:
    result = ValidationResult()
    seen: set[str] = set()
    for row in rows:
        issues = validate_order(row, known_customer_ids, seen)
        seen.add(row.get("order_id", ""))
        if issues:
            result.issues.extend(issues)
        else:
            result.valid.append(Order.from_row(row))
    return result
