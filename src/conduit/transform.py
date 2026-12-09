"""Transform stage: normalize validated records for the warehouse.

Transforms are pure functions — no I/O — so they are easy to test:
derive the line total, split the order date into year/month parts, and
normalize region/channel casing.
"""

from __future__ import annotations

from .models import Customer, Order


def _title(value: str) -> str:
    return value.strip().title()


def transform_customer(customer: Customer) -> dict:
    return {
        "customer_id": customer.customer_id,
        "name": customer.name,
        "email": customer.email.lower(),
        "region": _title(customer.region),
        "segment": _title(customer.segment),
        "signup_date": customer.signup_date,
    }


def transform_order(order: Order) -> dict:
    year, month, _day = order.order_date.split("-")
    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "order_date": order.order_date,
        "order_year": int(year),
        "order_month": int(month),
        "region": _title(order.region),
        "channel": _title(order.channel),
        "category": order.category.strip(),
        "product": order.product.strip(),
        "quantity": order.quantity,
        "unit_price": round(order.unit_price, 2),
        "line_total": order.line_total,
    }
