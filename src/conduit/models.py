"""Record models for the operational data Conduit moves.

Customers and orders arrive as flat CSV/JSON rows. The models are plain
dataclasses; parsing and validation live in ``extract`` and ``validate``
so the models stay free of I/O.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Customer:
    customer_id: str
    name: str
    email: str
    region: str
    segment: str
    signup_date: str

    @classmethod
    def from_row(cls, row: dict[str, str]) -> "Customer":
        return cls(
            customer_id=str(row.get("customer_id", "")).strip(),
            name=str(row.get("name", "")).strip(),
            email=str(row.get("email", "")).strip(),
            region=str(row.get("region", "")).strip(),
            segment=str(row.get("segment", "")).strip(),
            signup_date=str(row.get("signup_date", "")).strip(),
        )


@dataclass
class Order:
    order_id: str
    customer_id: str
    order_date: str
    region: str
    channel: str
    category: str
    product: str
    quantity: int
    unit_price: float

    @classmethod
    def from_row(cls, row: dict[str, str]) -> "Order":
        return cls(
            order_id=str(row.get("order_id", "")).strip(),
            customer_id=str(row.get("customer_id", "")).strip(),
            order_date=str(row.get("order_date", "")).strip(),
            region=str(row.get("region", "")).strip(),
            channel=str(row.get("channel", "")).strip(),
            category=str(row.get("category", "")).strip(),
            product=str(row.get("product", "")).strip(),
            quantity=int(row.get("quantity", 0)),
            unit_price=float(row.get("unit_price", 0.0)),
        )

    @property
    def line_total(self) -> float:
        return round(self.quantity * self.unit_price, 2)
