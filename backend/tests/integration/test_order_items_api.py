from decimal import Decimal
from uuid import uuid4


BASE_URL = "/api/v1/order-items/"
MISSING_ID = 2_147_483_647


def _create_order_and_menu_item(client):
    marker = uuid4().hex
    user = client.post(
        "/api/v1/users/",
        json={
            "full_name": f"Order Item Test User {marker}",
            "email": f"order-item-{marker}@example.test",
            "password_hash": f"test-only-hash-{marker}",
        },
    )
    assert user.status_code == 201

    order = client.post(
        "/api/v1/orders/",
        json={
            "user_id": user.json()["id"],
            "subtotal": "18.00",
            "delivery_fee": "0.00",
            "total": "18.00",
        },
    )
    assert order.status_code == 201

    category = client.post(
        "/api/v1/categories/",
        json={"name": f"Order Item Category {marker}"},
    )
    assert category.status_code == 201

    menu_item = client.post(
        "/api/v1/menu-items/",
        json={
            "category_id": category.json()["id"],
            "name": f"Order Item Menu Item {marker}",
            "price": "9.00",
        },
    )
    assert menu_item.status_code == 201
    return order.json(), menu_item.json()


def test_order_item_create_list_get_patch_delete_with_relationships(client):
    order, menu_item = _create_order_and_menu_item(client)
    created = client.post(
        BASE_URL,
        json={
            "order_id": order["id"],
            "menu_item_id": menu_item["id"],
            "quantity": 2,
            "unit_price": "9.00",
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

    fetched = client.get(f"{BASE_URL}{order_item['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == order_item

    updated = client.patch(
        f"{BASE_URL}{order_item['id']}",
        json={"quantity": 3, "unit_price": "8.50"},
    )
    assert updated.status_code == 200
    assert updated.json()["order_id"] == order["id"]
    assert updated.json()["menu_item_id"] == menu_item["id"]
    assert updated.json()["quantity"] == 3
    assert Decimal(str(updated.json()["unit_price"])) == Decimal("8.50")

    deleted = client.delete(f"{BASE_URL}{order_item['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{order_item['id']}").status_code == 404


def test_order_item_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={
            "order_id": 1,
            "menu_item_id": 1,
            "quantity": 0,
            "unit_price": "-1.00",
        },
    )
    assert invalid.status_code == 422


def test_order_item_missing_order_or_menu_item_returns_422(client):
    order, menu_item = _create_order_and_menu_item(client)
    payload = {
        "order_id": order["id"],
        "menu_item_id": menu_item["id"],
        "quantity": 1,
        "unit_price": "9.00",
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
