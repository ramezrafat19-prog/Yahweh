from decimal import Decimal
from uuid import uuid4


BASE_URL = "/api/v1/orders/"
MISSING_ID = 2_147_483_647


def _create_user(client):
    marker = uuid4().hex
    response = client.post(
        "/api/v1/users/",
        json={
            "full_name": f"Order Test User {marker}",
            "email": f"order-{marker}@example.test",
            "password_hash": f"test-only-hash-{marker}",
        },
    )
    assert response.status_code == 201
    return response.json()


def _create_address(client, user_id):
    response = client.post(
        "/api/v1/addresses/",
        json={
            "user_id": user_id,
            "label": "Order Test Address",
            "city": "Test City",
            "street": "Test Street",
        },
    )
    assert response.status_code == 201
    return response.json()


def _order_payload(user_id, address_id=None):
    return {
        "user_id": user_id,
        "address_id": address_id,
        "status": "pending",
        "subtotal": "25.50",
        "delivery_fee": "2.00",
        "total": "27.50",
        "notes": "Integration test order",
    }


def test_order_create_list_get_patch_delete_with_user_and_address(client):
    user = _create_user(client)
    address = _create_address(client, user["id"])
    created = client.post(
        BASE_URL,
        json=_order_payload(user["id"], address["id"]),
    )

    assert created.status_code == 201
    order = created.json()
    assert set(order) == {
        "id",
        "user_id",
        "address_id",
        "status",
        "subtotal",
        "delivery_fee",
        "total",
        "notes",
        "created_at",
        "updated_at",
    }
    assert order["user_id"] == user["id"]
    assert order["address_id"] == address["id"]
    assert order["status"] == "pending"
    assert Decimal(str(order["subtotal"])) == Decimal("25.50")
    assert Decimal(str(order["delivery_fee"])) == Decimal("2.00")
    assert Decimal(str(order["total"])) == Decimal("27.50")

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == order["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{order['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == order

    updated = client.patch(
        f"{BASE_URL}{order['id']}",
        json={
            "status": "confirmed",
            "subtotal": "30.00",
            "delivery_fee": "3.00",
            "total": "33.00",
            "notes": "Updated integration order",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["user_id"] == user["id"]
    assert updated.json()["address_id"] == address["id"]
    assert updated.json()["status"] == "confirmed"
    assert Decimal(str(updated.json()["total"])) == Decimal("33.00")
    assert updated.json()["notes"] == "Updated integration order"

    deleted = client.delete(f"{BASE_URL}{order['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{order['id']}").status_code == 404


def test_order_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={
            "user_id": 1,
            "subtotal": "-1.00",
            "delivery_fee": "0.00",
            "total": "1.00",
        },
    )
    assert invalid.status_code == 422


def test_order_missing_or_mismatched_references_return_422(client):
    user = _create_user(client)
    other_user = _create_user(client)
    address = _create_address(client, user["id"])
    other_address = _create_address(client, other_user["id"])
    payload = _order_payload(user["id"], address["id"])

    missing_user = client.post(
        BASE_URL,
        json={**payload, "user_id": MISSING_ID},
    )
    assert missing_user.status_code == 422
    assert missing_user.json()["detail"] == "User not found"

    missing_address = client.post(
        BASE_URL,
        json={**payload, "address_id": MISSING_ID},
    )
    assert missing_address.status_code == 422
    assert missing_address.json()["detail"] == "Address not found"

    mismatched_address = client.post(
        BASE_URL,
        json={**payload, "address_id": other_address["id"]},
    )
    assert mismatched_address.status_code == 422
    assert (
        mismatched_address.json()["detail"]
        == "Address does not belong to the specified user"
    )

    created = client.post(BASE_URL, json=payload)
    assert created.status_code == 201
    mismatched_update = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"address_id": other_address["id"]},
    )
    assert mismatched_update.status_code == 422


def test_missing_order_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"status": "confirmed"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_order_with_payment_cannot_be_deleted(client):
    user = _create_user(client)
    order = client.post(BASE_URL, json=_order_payload(user["id"]))
    assert order.status_code == 201

    payment = client.post(
        "/api/v1/payments/",
        json={
            "order_id": order.json()["id"],
            "amount": "27.50",
            "method": "test",
        },
    )
    assert payment.status_code == 201

    deleted = client.delete(f"{BASE_URL}{order.json()['id']}")
    assert deleted.status_code == 409
    assert client.get(f"{BASE_URL}{order.json()['id']}").status_code == 200


def test_order_with_order_item_cannot_be_deleted(client):
    user = _create_user(client)
    marker = uuid4().hex
    category = client.post(
        "/api/v1/categories/",
        json={"name": f"Order Dependency Category {marker}"},
    )
    assert category.status_code == 201

    menu_item = client.post(
        "/api/v1/menu-items/",
        json={
            "category_id": category.json()["id"],
            "name": f"Order Dependency Item {marker}",
            "price": "9.50",
        },
    )
    assert menu_item.status_code == 201

    order = client.post(
        BASE_URL,
        json=_order_payload(user["id"]),
    )
    assert order.status_code == 201

    order_item = client.post(
        "/api/v1/order-items/",
        json={
            "order_id": order.json()["id"],
            "menu_item_id": menu_item.json()["id"],
            "quantity": 1,
            "unit_price": "9.50",
        },
    )
    assert order_item.status_code == 201

    deleted = client.delete(f"{BASE_URL}{order.json()['id']}")
    assert deleted.status_code == 409

    retained_order = client.get(f"{BASE_URL}{order.json()['id']}")
    assert retained_order.status_code == 200
    assert retained_order.json()["id"] == order.json()["id"]
