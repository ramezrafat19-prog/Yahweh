from decimal import Decimal
from uuid import uuid4

from integration.auth_helpers import create_authenticated_admin
from integration.order_helpers import create_menu_item, create_order

BASE_URL = "/api/v1/payments/"
MISSING_ID = 2_147_483_647


def _create_order(client):
    marker = uuid4().hex
    create_authenticated_admin(
        client,
        {
            "full_name": f"Payment Test User {marker}",
            "email": f"payment-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )

    menu_item = create_menu_item(client)
    return create_order(
        client,
        [{"menu_item_id": menu_item["id"], "quantity": 1}],
    )


def _payment_payload(order_id):
    return {
        "order_id": order_id,
        "method": "test",
    }


def test_payment_create_list_get_patch_delete_with_order(client):
    order = _create_order(client)
    created = client.post(
        BASE_URL,
        json=_payment_payload(order["id"]),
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
    assert Decimal(str(payment["amount"])) == Decimal("9.50")
    assert payment["method"] == "test"
    assert payment["status"] == "pending"
    assert payment["paid_at"] is None
    assert "transaction_id" not in payment

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == payment["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{payment['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == payment

    updated = client.patch(
        f"{BASE_URL}{payment['id']}",
        json={"method": "manual-test"},
    )
    assert updated.status_code == 200
    assert updated.json()["order_id"] == order["id"]
    assert Decimal(str(updated.json()["amount"])) == Decimal("9.50")
    assert updated.json()["method"] == "manual-test"
    assert updated.json()["status"] == "pending"
    assert "transaction_id" not in updated.json()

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


def test_payment_patch_zero_amount_returns_422(client):
    order = _create_order(client)
    created = client.post(
        BASE_URL,
        json=_payment_payload(order["id"]),
    )
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"amount": "0.00"},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_payment_client_cannot_set_financial_or_provider_fields(client):
    order = _create_order(client)
    created = client.post(
        BASE_URL,
        json=_payment_payload(order["id"]),
    )
    assert created.status_code == 201
    original = created.json()

    forged_create = client.post(
        BASE_URL,
        json={
            **_payment_payload(order["id"]),
            "amount": "16.75",
            "status": "paid",
            "transaction_id": "client-supplied",
            "paid_at": "2026-01-01T00:00:00Z",
        },
    )
    assert forged_create.status_code == 422

    forged_update = client.patch(
        f"{BASE_URL}{original['id']}",
        json={
            "amount": "16.75",
            "status": "paid",
            "transaction_id": "client-supplied",
            "paid_at": "2026-01-01T00:00:00Z",
        },
    )
    assert forged_update.status_code == 422
    assert client.get(f"{BASE_URL}{original['id']}").json() == original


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


def test_missing_payment_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"method": "manual-test"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_payment_access_is_scoped_through_its_order(client):
    order = _create_order(client)
    payment = client.post(
        BASE_URL,
        json=_payment_payload(order["id"]),
    )
    assert payment.status_code == 201

    marker = uuid4().hex
    create_authenticated_admin(
        client,
        {
            "full_name": f"Other Payment User {marker}",
            "email": f"other-payment-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )
    payment_url = f"{BASE_URL}{payment.json()['id']}"
    assert client.get(BASE_URL).json() == []
    assert client.get(payment_url).status_code == 404
    assert client.patch(payment_url, json={"method": "manual-test"}).status_code == 404
    assert client.delete(payment_url).status_code == 404
    foreign_payment = client.post(
        BASE_URL,
        json=_payment_payload(order["id"]),
    )
    assert foreign_payment.status_code == 404
