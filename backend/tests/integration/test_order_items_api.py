from decimal import Decimal
from uuid import uuid4

from integration.auth_helpers import create_authenticated_admin
from integration.order_helpers import create_menu_item, create_order

BASE_URL = "/api/v1/order-items/"
MISSING_ID = 2_147_483_647


def _create_order_and_menu_item(client):
    marker = uuid4().hex
    user = create_authenticated_admin(
        client,
        {
            "full_name": f"Order Item Test User {marker}",
            "email": f"order-item-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )

    menu_item = create_menu_item(client, price="9.00")
    order = create_order(
        client,
        [{"menu_item_id": menu_item["id"], "quantity": 1}],
    )
    initial_item = order["items"][0]
    removed = client.delete(f"{BASE_URL}{initial_item['id']}")
    assert removed.status_code == 204
    order = client.get(f"/api/v1/orders/{order['id']}").json()
    return order, menu_item


def test_order_item_create_list_get_patch_delete_with_relationships(client):
    order, menu_item = _create_order_and_menu_item(client)
    created = client.post(
        BASE_URL,
        json={
            "order_id": order["id"],
            "menu_item_id": menu_item["id"],
            "quantity": 2,
        },
    )

    assert created.status_code == 201
    order_item = created.json()
    assert order_item == {
        "id": order_item["id"],
        "order_id": order["id"],
        "menu_item_id": menu_item["id"],
        "quantity": 2,
        "unit_price": "9.00",
    }

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == order_item["id"] for item in listed.json())

    order_after_create = client.get(f"/api/v1/orders/{order['id']}")
    assert order_after_create.status_code == 200
    assert Decimal(str(order_after_create.json()["subtotal"])) == Decimal("18.00")
    assert Decimal(str(order_after_create.json()["delivery_fee"])) == Decimal("0.00")
    assert Decimal(str(order_after_create.json()["total"])) == Decimal("18.00")

    fetched = client.get(f"{BASE_URL}{order_item['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == order_item

    updated = client.patch(
        f"{BASE_URL}{order_item['id']}",
        json={"quantity": 3},
    )
    assert updated.status_code == 200
    assert updated.json()["order_id"] == order["id"]
    assert updated.json()["menu_item_id"] == menu_item["id"]
    assert updated.json()["quantity"] == 3
    assert Decimal(str(updated.json()["unit_price"])) == Decimal("9.00")

    order_after_update = client.get(f"/api/v1/orders/{order['id']}")
    assert order_after_update.status_code == 200
    assert Decimal(str(order_after_update.json()["subtotal"])) == Decimal("27.00")
    assert Decimal(str(order_after_update.json()["delivery_fee"])) == Decimal("0.00")
    assert Decimal(str(order_after_update.json()["total"])) == Decimal("27.00")

    deleted = client.delete(f"{BASE_URL}{order_item['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{order_item['id']}").status_code == 404

    order_after_delete = client.get(f"/api/v1/orders/{order['id']}")
    assert order_after_delete.status_code == 200
    assert Decimal(str(order_after_delete.json()["subtotal"])) == Decimal("0.00")
    assert Decimal(str(order_after_delete.json()["delivery_fee"])) == Decimal("0.00")
    assert Decimal(str(order_after_delete.json()["total"])) == Decimal("0.00")


def test_order_item_product_change_uses_menu_item_price(client):
    order, menu_item = _create_order_and_menu_item(client)
    marker = uuid4().hex
    replacement_menu_item = client.post(
        "/api/v1/menu-items/",
        json={
            "category_id": menu_item["category_id"],
            "name": f"Replacement Order Item {marker}",
            "price": "4.25",
        },
    )
    assert replacement_menu_item.status_code == 201

    created = client.post(
        BASE_URL,
        json={
            "order_id": order["id"],
            "menu_item_id": menu_item["id"],
            "quantity": 2,
        },
    )
    assert created.status_code == 201

    updated = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"menu_item_id": replacement_menu_item.json()["id"]},
    )
    assert updated.status_code == 200
    assert Decimal(str(updated.json()["unit_price"])) == Decimal("4.25")

    updated_order = client.get(f"/api/v1/orders/{order['id']}")
    assert updated_order.status_code == 200
    assert Decimal(str(updated_order.json()["subtotal"])) == Decimal("8.50")
    assert Decimal(str(updated_order.json()["delivery_fee"])) == Decimal("0.00")
    assert Decimal(str(updated_order.json()["total"])) == Decimal("8.50")


def test_order_item_reassignment_recalculates_both_orders(client):
    order, menu_item = _create_order_and_menu_item(client)
    second_order = create_order(
        client,
        [{"menu_item_id": menu_item["id"], "quantity": 1}],
    )
    initial_item = second_order["items"][0]
    assert client.delete(f"{BASE_URL}{initial_item['id']}").status_code == 204

    created = client.post(
        BASE_URL,
        json={
            "order_id": order["id"],
            "menu_item_id": menu_item["id"],
            "quantity": 2,
        },
    )
    assert created.status_code == 201

    updated = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"order_id": second_order["id"]},
    )
    assert updated.status_code == 200

    original_order = client.get(f"/api/v1/orders/{order['id']}")
    assert original_order.status_code == 200
    assert Decimal(str(original_order.json()["subtotal"])) == Decimal("0.00")
    assert Decimal(str(original_order.json()["total"])) == Decimal("0.00")

    updated_order = client.get(f"/api/v1/orders/{second_order['id']}")
    assert updated_order.status_code == 200
    assert Decimal(str(updated_order.json()["subtotal"])) == Decimal("18.00")
    assert Decimal(str(updated_order.json()["total"])) == Decimal("18.00")


def test_order_item_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={
            "order_id": 1,
            "menu_item_id": 1,
            "quantity": 0,
        },
    )
    assert invalid.status_code == 422


def test_order_item_client_cannot_set_unit_price(client):
    order, menu_item = _create_order_and_menu_item(client)
    forged_create = client.post(
        BASE_URL,
        json={
            "order_id": order["id"],
            "menu_item_id": menu_item["id"],
            "quantity": 2,
            "unit_price": "0.01",
        },
    )
    assert forged_create.status_code == 422

    created = client.post(
        BASE_URL,
        json={
            "order_id": order["id"],
            "menu_item_id": menu_item["id"],
            "quantity": 2,
        },
    )
    assert created.status_code == 201
    original = created.json()
    original_order = client.get(f"/api/v1/orders/{order['id']}").json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"quantity": 3, "unit_price": "0.01"},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original
    assert client.get(f"/api/v1/orders/{order['id']}").json() == original_order


def test_order_item_missing_order_or_menu_item_returns_422(client):
    order, menu_item = _create_order_and_menu_item(client)
    payload = {
        "order_id": order["id"],
        "menu_item_id": menu_item["id"],
        "quantity": 1,
    }

    missing_order = client.post(
        BASE_URL,
        json={**payload, "order_id": MISSING_ID},
    )
    assert missing_order.status_code == 422
    assert missing_order.json()["detail"] == "Order not found"

    missing_menu_item = client.post(
        BASE_URL,
        json={**payload, "menu_item_id": MISSING_ID},
    )
    assert missing_menu_item.status_code == 422
    assert missing_menu_item.json()["detail"] == "Menu item not found"

    created = client.post(BASE_URL, json=payload)
    assert created.status_code == 201

    missing_order_update = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"order_id": MISSING_ID},
    )
    assert missing_order_update.status_code == 422
    assert missing_order_update.json()["detail"] == "Order not found"

    missing_menu_item_update = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"menu_item_id": MISSING_ID},
    )
    assert missing_menu_item_update.status_code == 422
    assert missing_menu_item_update.json()["detail"] == "Menu item not found"


def test_missing_order_item_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"quantity": 2},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_order_item_access_is_scoped_through_its_order(client):
    order, menu_item = _create_order_and_menu_item(client)
    item = client.post(
        BASE_URL,
        json={
            "order_id": order["id"],
            "menu_item_id": menu_item["id"],
            "quantity": 1,
        },
    )
    assert item.status_code == 201

    marker = uuid4().hex
    create_authenticated_admin(
        client,
        {
            "full_name": f"Other Order Item User {marker}",
            "email": f"other-order-item-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )
    item_url = f"{BASE_URL}{item.json()['id']}"
    assert client.get(BASE_URL).json() == []
    assert client.get(item_url).status_code == 404
    assert client.patch(item_url, json={"quantity": 2}).status_code == 404
    assert client.delete(item_url).status_code == 404
    foreign_order_item = client.post(
        BASE_URL,
        json={
            "order_id": order["id"],
            "menu_item_id": menu_item["id"],
            "quantity": 1,
        },
    )
    assert foreign_order_item.status_code == 404
