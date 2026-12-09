from conduit.extract import parse_csv, parse_json, parse_records
from conduit.transform import transform_customer, transform_order
from conduit.models import Customer, Order


def test_parse_csv():
    rows = parse_csv(b"order_id,quantity\nORD-1,2\nORD-2,3\n")
    assert rows == [
        {"order_id": "ORD-1", "quantity": "2"},
        {"order_id": "ORD-2", "quantity": "3"},
    ]


def test_parse_json_list_and_records_wrapper():
    assert parse_json(b'[{"a": "1"}]') == [{"a": "1"}]
    assert parse_json(b'{"records": [{"a": "1"}]}') == [{"a": "1"}]


def test_parse_records_rejects_unknown_extension():
    try:
        parse_records("raw/data.parquet", b"")
    except ValueError as exc:
        assert "unsupported file type" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_transform_order_derives_totals_and_date_parts():
    order = Order(
        order_id="ORD-1", customer_id="CUST-1001", order_date="2026-03-14",
        region="north", channel="online", category="Books", product="Guide",
        quantity=3, unit_price=10.0,
    )
    out = transform_order(order)
    assert out["line_total"] == 30.0
    assert out["order_year"] == 2026 and out["order_month"] == 3
    assert out["region"] == "North" and out["channel"] == "Online"


def test_transform_customer_lowercases_email():
    customer = Customer(
        customer_id="CUST-1", name="Ava M.", email="AVA@Example.COM",
        region="south", segment="consumer", signup_date="2025-01-01",
    )
    assert transform_customer(customer)["email"] == "ava@example.com"
