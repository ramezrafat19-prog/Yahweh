from decimal import Decimal
from uuid import uuid4

from sqlalchemy.exc import SQLAlchemyError

from integration.auth_helpers import (
    authenticate_as_user,
    create_authenticated_admin,
)
from integration.order_helpers import (
    create_menu_item,
    order_payload,
)

BASE_URL = "/api/v1/orders/"
MISSING_ID = 2_147_483_647


def _create_user(client):
    marker = uuid4().hex
    return create_authenticated_admin(
        client,
        {
            "full_name": f"Order Test User {marker}",
            "email": f"order-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )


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


def test_order_create_list_get_patch_delete_with_user_and_address(client):
    user = _create_user(client)
    address = _create_address(client, user["id"])
    menu_item = create_menu_item(client, price="12.25")
    second_menu_item = create_menu_item(client, price="4.25")
    created = client.post(
        BASE_URL,
        json=order_payload(
            [
                {"menu_item_id": menu_item["id"], "quantity": 2},
                {"menu_item_id": second_menu_item["id"], "quantity": 1},
            ],
            address["id"],
            "Integration test order",
        ),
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
        "items",
    }
    assert order["user_id"] == user["id"]
    assert order["address_id"] == address["id"]
    assert order["status"] == "pending"
    assert Decimal(str(order["subtotal"])) == Decimal("28.75")
    assert Decimal(str(order["delivery_fee"])) == Decimal("0.00")
    assert Decimal(str(order["total"])) == Decimal("28.75")
    assert [
        (item["menu_item_id"], item["quantity"], item["unit_price"])
        for item in order["items"]
    ] == [
        (menu_item["id"], 2, "12.25"),
        (second_menu_item["id"], 1, "4.25"),
    ]

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == order["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{order['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == order

    updated = client.patch(
        f"{BASE_URL}{order['id']}",
        json={"notes": "Updated integration order"},
    )
    assert updated.status_code == 200
    assert updated.json()["user_id"] == user["id"]
    assert updated.json()["address_id"] == address["id"]
    assert updated.json()["status"] == "pending"
    assert Decimal(str(updated.json()["subtotal"])) == Decimal("28.75")
    assert Decimal(str(updated.json()["delivery_fee"])) == Decimal("0.00")
    assert Decimal(str(updated.json()["total"])) == Decimal("28.75")
    assert updated.json()["notes"] == "Updated integration order"

    for item in order["items"]:
        removed = client.delete(f"/api/v1/order-items/{item['id']}")
        assert removed.status_code == 204

    deleted = client.delete(f"{BASE_URL}{order['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{order['id']}").status_code == 404


def test_order_validation_returns_422(client):
    menu_item = create_menu_item(client)
    invalid = client.post(
        BASE_URL,
        json={
            "items": [
                {"menu_item_id": menu_item["id"], "quantity": 1},
            ],
            "user_id": 1,
            "subtotal": "-1.00",
            "delivery_fee": "0.00",
            "total": "1.00",
        },
    )
    assert invalid.status_code == 422


def test_order_patch_negative_subtotal_returns_422(client):
    user = _create_user(client)
    address = _create_address(client, user["id"])
    menu_item = create_menu_item(client)
    created = client.post(
        BASE_URL,
        json=order_payload(
            [{"menu_item_id": menu_item["id"], "quantity": 1}],
            address["id"],
        ),
    )
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"subtotal": "-1.00"},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_order_client_cannot_set_financial_fields(client):
    menu_item = create_menu_item(client)
    payload = order_payload(
        [{"menu_item_id": menu_item["id"], "quantity": 1}]
    )
    created = client.post(BASE_URL, json=payload)
    assert created.status_code == 201
    original = created.json()

    forged_create = client.post(
        BASE_URL,
        json={
            **payload,
            "status": "confirmed",
            "subtotal": "1.00",
            "delivery_fee": "0.00",
            "total": "1.00",
        },
    )
    assert forged_create.status_code == 422

    forged_update = client.patch(
        f"{BASE_URL}{original['id']}",
        json={
            "status": "confirmed",
            "subtotal": "1.00",
            "delivery_fee": "0.00",
            "total": "1.00",
        },
    )
    assert forged_update.status_code == 422
    assert client.get(f"{BASE_URL}{original['id']}").json() == original


def test_order_missing_or_mismatched_references_return_422(client):
    user = _create_user(client)
    other_user = _create_user(client)
    authenticate_as_user(client, user)
    address = _create_address(client, user["id"])
    authenticate_as_user(client, other_user)
    other_address = _create_address(client, other_user["id"])
    authenticate_as_user(client, user)
    menu_item = create_menu_item(client)
    payload = order_payload(
        [{"menu_item_id": menu_item["id"], "quantity": 1}],
        address["id"],
    )

    missing_address = client.post(
        BASE_URL,
        json={**payload, "address_id": MISSING_ID},
    )
    assert missing_address.status_code == 422
    assert missing_address.json()["detail"] == "Address not found"

    missing_menu_item = client.post(
        BASE_URL,
        json=order_payload(
            [{"menu_item_id": MISSING_ID, "quantity": 1}],
            address["id"],
        ),
    )
    assert missing_menu_item.status_code == 422
    assert missing_menu_item.json()["detail"] == "Menu item not found"

    mismatched_address = client.post(
        BASE_URL,
        json={**payload, "address_id": other_address["id"]},
    )
    assert mismatched_address.status_code == 404

    created = client.post(BASE_URL, json=payload)
    assert created.status_code == 201
    mismatched_update = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"address_id": other_address["id"]},
    )
    assert mismatched_update.status_code == 404


def test_missing_order_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"notes": "Missing order"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_order_access_is_scoped_to_authenticated_user(client):
    owner = _create_user(client)
    menu_item = create_menu_item(client)
    payload = order_payload(
        [{"menu_item_id": menu_item["id"], "quantity": 1}]
    )
    order = client.post(BASE_URL, json=payload)
    assert order.status_code == 201

    _create_user(client)
    order_url = f"{BASE_URL}{order.json()['id']}"
    assert client.get(BASE_URL).json() == []
    assert client.get(order_url).status_code == 404
    assert client.patch(order_url, json={"notes": "Not the owner"}).status_code == 404
    assert client.delete(order_url).status_code == 404
    attempted_impersonation = client.post(
        BASE_URL,
        json={**payload, "user_id": owner["id"]},
    )
    assert attempted_impersonation.status_code == 422


def test_order_with_payment_cannot_be_deleted(client):
    _create_user(client)
    menu_item = create_menu_item(client)
    order = client.post(
        BASE_URL,
        json=order_payload(
            [{"menu_item_id": menu_item["id"], "quantity": 1}]
        ),
    )
    assert order.status_code == 201

    payment = client.post(
        "/api/v1/payments/",
        json={
            "order_id": order.json()["id"],
            "method": "test",
        },
    )
    assert payment.status_code == 201

    deleted = client.delete(f"{BASE_URL}{order.json()['id']}")
    assert deleted.status_code == 409
    assert client.get(f"{BASE_URL}{order.json()['id']}").status_code == 200


def test_order_with_order_item_cannot_be_deleted(client):
    menu_item = create_menu_item(client, price="9.50")
    order = client.post(
        BASE_URL,
        json=order_payload(
            [{"menu_item_id": menu_item["id"], "quantity": 1}]
        ),
    )
    assert order.status_code == 201
    priced_order = client.get(f"{BASE_URL}{order.json()['id']}")
    assert priced_order.status_code == 200
    assert Decimal(str(priced_order.json()["subtotal"])) == Decimal("9.50")
    assert Decimal(str(priced_order.json()["total"])) == Decimal("9.50")
    assert priced_order.json()["items"][0]["menu_item_id"] == menu_item["id"]

    deleted = client.delete(f"{BASE_URL}{order.json()['id']}")
    assert deleted.status_code == 409

    retained_order = client.get(f"{BASE_URL}{order.json()['id']}")
    assert retained_order.status_code == 200
    assert retained_order.json()["id"] == order.json()["id"]


def test_order_requires_items_and_rejects_duplicate_menu_items(client):
    menu_item = create_menu_item(client)
    empty_order = client.post(BASE_URL, json=order_payload([]))
    duplicate_items = client.post(
        BASE_URL,
        json=order_payload(
            [
                {"menu_item_id": menu_item["id"], "quantity": 1},
                {"menu_item_id": menu_item["id"], "quantity": 2},
            ]
        ),
    )

    assert empty_order.status_code == 422
    assert duplicate_items.status_code == 422


def test_order_rejects_unavailable_menu_item(client):
    menu_item = create_menu_item(client, is_available=False)
    existing_orders = client.get(BASE_URL).json()

    response = client.post(
        BASE_URL,
        json=order_payload(
            [{"menu_item_id": menu_item["id"], "quantity": 1}]
        ),
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "One or more menu items are unavailable"
    assert client.get(BASE_URL).json() == existing_orders


def test_order_creation_rolls_back_after_item_insert_failure(
    client,
    monkeypatch,
):
    from app.models.order_item import OrderItem
    import app.services.order_service as order_service

    menu_item = create_menu_item(client)
    existing_orders = client.get(BASE_URL).json()

    def fail_after_item_insert(db, order, requested_items, menu_items_by_id):
        requested_item = requested_items[0]
        menu_item_record = menu_items_by_id[requested_item.menu_item_id]
        db.add(
            OrderItem(
                order_id=order.id,
                menu_item_id=menu_item_record.id,
                quantity=requested_item.quantity,
                unit_price=menu_item_record.price,
            )
        )
        db.flush()
        raise SQLAlchemyError("Simulated order-item insert failure")

    monkeypatch.setattr(
        order_service,
        "_add_order_items",
        fail_after_item_insert,
    )
    response = client.post(
        BASE_URL,
        json=order_payload(
            [{"menu_item_id": menu_item["id"], "quantity": 1}]
        ),
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Database error occurred"
    assert client.get(BASE_URL).json() == existing_orders


def test_order_creation_requires_authentication(client):
    menu_item = create_menu_item(client)
    authorization = client.headers.pop("Authorization")
    try:
        response = client.post(
            BASE_URL,
            json=order_payload(
                [{"menu_item_id": menu_item["id"], "quantity": 1}]
            ),
        )
    finally:
        client.headers["Authorization"] = authorization

    assert response.status_code == 401
