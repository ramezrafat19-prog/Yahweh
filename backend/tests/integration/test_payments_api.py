from decimal import Decimal
from uuid import uuid4


BASE_URL = "/api/v1/payments/"
MISSING_ID = 2_147_483_647


def _create_order(client):
    marker = uuid4().hex
    user = client.post(
        "/api/v1/users/",
        json={
            "full_name": f"Payment Test User {marker}",
            "email": f"payment-{marker}@example.test",
            "password_hash": f"test-only-hash-{marker}",
        },
    )
    assert user.status_code == 201

    order = client.post(
        "/api/v1/orders/",
        json={
            "user_id": user.json()["id"],
            "subtotal": "16.75",
            "delivery_fee": "0.00",
            "total": "16.75",
        },
    )
    assert order.status_code == 201
    return order.json()


def _payment_payload(order_id, transaction_id=None):
    payload = {
        "order_id": order_id,
        "amount": "16.75",
        "method": "test",
        "status": "pending",
    }
    if transaction_id is not None:
        payload["transaction_id"] = transaction_id
    return payload


def test_payment_create_list_get_patch_delete_with_order(client):
    order = _create_order(client)
    transaction_id = f"test-only-transaction-{uuid4().hex}"
    created = client.post(
        BASE_URL,
        json=_payment_payload(order["id"], transaction_id),
    )

    assert created.status_code == 201
    payment = created.json()
    assert set(payment) == {
        "id",
        "order_id",
        "amount",
        "method",
        "status",
        "paid_at",
        "created_at",
    }
    assert payment["order_id"] == order["id"]
    assert Decimal(str(payment["amount"])) == Decimal("16.75")
    assert payment["method"] == "test"
    assert payment["status"] == "pending"
    assert payment["paid_at"] is None
    assert "transaction_id" not in payment
    assert transaction_id not in created.text

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == payment["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{payment['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == payment

    updated = client.patch(
        f"{BASE_URL}{payment['id']}",
        json={"amount": "17.25", "method": "manual-test"},
    )
    assert updated.status_code == 200
    assert updated.json()["order_id"] == order["id"]
    assert Decimal(str(updated.json()["amount"])) == Decimal("17.25")
    assert updated.json()["method"] == "manual-test"
    assert updated.json()["status"] == "pending"
    assert "transaction_id" not in updated.json()
    assert transaction_id not in updated.text

    deleted = client.delete(f"{BASE_URL}{payment['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{payment['id']}").status_code == 404


def test_payment_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={
            "order_id": 1,
            "amount": "0.00",
            "method": "test",
        },
    )
    assert invalid.status_code == 422


def test_payment_missing_order_reference_returns_422(client):
    order = _create_order(client)
    payment = client.post(
        BASE_URL,
        json=_payment_payload(order["id"]),
    )
    assert payment.status_code == 201

    missing_order = client.post(
        BASE_URL,
        json=_payment_payload(MISSING_ID),
    )
    assert missing_order.status_code == 422
    assert missing_order.json()["detail"] == "Order not found"

    missing_order_update = client.patch(
        f"{BASE_URL}{payment.json()['id']}",
        json={"order_id": MISSING_ID},
    )
    assert missing_order_update.status_code == 422
    assert missing_order_update.json()["detail"] == "Order not found"


def test_payment_duplicate_transaction_id_create_and_update_return_409(client):
    order = _create_order(client)
    transaction_id = f"test-only-transaction-{uuid4().hex}"
    first = client.post(
        BASE_URL,
        json=_payment_payload(order["id"], transaction_id),
    )
    second = client.post(
        BASE_URL,
        json=_payment_payload(
            order["id"],
            f"test-only-transaction-{uuid4().hex}",
        ),
    )
    assert first.status_code == 201
    assert second.status_code == 201

    duplicate_create = client.post(
        BASE_URL,
        json=_payment_payload(order["id"], transaction_id),
    )
    assert duplicate_create.status_code == 409

    duplicate_update = client.patch(
        f"{BASE_URL}{second.json()['id']}",
        json={"transaction_id": transaction_id},
    )
    assert duplicate_update.status_code == 409


def test_missing_payment_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"amount": "12.00"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404
