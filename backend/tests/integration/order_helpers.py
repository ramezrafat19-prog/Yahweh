from uuid import uuid4

from fastapi.testclient import TestClient


def create_menu_item(
    client: TestClient,
    price: str = "9.50",
    is_available: bool = True,
) -> dict:
    marker = uuid4().hex
    category = client.post(
        "/api/v1/categories/",
        json={"name": f"Checkout Test Category {marker}"},
    )
    assert category.status_code == 201

    menu_item = client.post(
        "/api/v1/menu-items/",
        json={
            "category_id": category.json()["id"],
            "name": f"Checkout Test Item {marker}",
            "price": price,
            "is_available": is_available,
        },
    )
    assert menu_item.status_code == 201
    return menu_item.json()


def order_payload(
    items: list[dict],
    address_id: int | None = None,
    notes: str | None = None,
) -> dict:
    return {
        "items": items,
        "address_id": address_id,
        "notes": notes,
    }


def create_order(
    client: TestClient,
    items: list[dict],
    address_id: int | None = None,
    notes: str | None = None,
) -> dict:
    response = client.post(
        "/api/v1/orders/",
        json=order_payload(items, address_id, notes),
    )
    assert response.status_code == 201
    return response.json()
