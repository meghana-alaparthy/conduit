from conduit.validate import validate_customers, validate_orders

GOOD_CUSTOMER = {
    "customer_id": "CUST-1001", "name": "Ava M.", "email": "ava@example.com",
    "region": "North", "segment": "Consumer", "signup_date": "2025-01-04",
}

GOOD_ORDER = {
    "order_id": "ORD-1001", "customer_id": "CUST-1001", "order_date": "2026-03-14",
    "region": "North", "channel": "Online", "category": "Books",
    "product": "Guide", "quantity": "2", "unit_price": "10.00",
}


def test_valid_customer_passes():
    result = validate_customers([GOOD_CUSTOMER])
    assert len(result.valid) == 1 and not result.issues


def test_customer_validation_catches_bad_email_region_and_date():
    row = dict(GOOD_CUSTOMER, email="not-an-email", region="Nowhere", signup_date="2026-13-40")
    result = validate_customers([row])
    assert not result.valid
    fields = {i.field for i in result.issues}
    assert {"email", "region", "signup_date"} <= fields


def test_duplicate_customer_ids_rejected():
    result = validate_customers([GOOD_CUSTOMER, GOOD_CUSTOMER])
    assert len(result.valid) == 1
    assert any("duplicate" in i.message for i in result.issues)


def test_valid_order_passes():
    result = validate_orders([GOOD_ORDER], {"CUST-1001"})
    assert len(result.valid) == 1 and not result.issues


def test_order_validation_catches_unknown_customer_negative_qty_and_bad_date():
    rows = [
        dict(GOOD_ORDER, order_id="ORD-1", customer_id="CUST-9999"),
        dict(GOOD_ORDER, order_id="ORD-2", quantity="-1"),
        dict(GOOD_ORDER, order_id="ORD-3", order_date="2026-02-30"),
    ]
    result = validate_orders(rows, {"CUST-1001"})
    assert not result.valid
    fields = {i.field for i in result.issues}
    assert {"customer_id", "quantity", "order_date"} <= fields


def test_duplicate_order_ids_rejected():
    result = validate_orders([GOOD_ORDER, GOOD_ORDER], {"CUST-1001"})
    assert len(result.valid) == 1
    assert any("duplicate" in i.message for i in result.issues)
