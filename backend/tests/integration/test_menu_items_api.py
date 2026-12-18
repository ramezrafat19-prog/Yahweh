from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select


BASE_URL = "/api/v1/menu-items/"
MISSING_ID = 2_147_483_647


def _create_prerequisites(client):
    marker = uuid4().hex
    category = client.post(
        "/api/v1/categories/",
        json={"name": f"Menu Item Category {marker}"},
    )
    ingredient = client.post(
        "/api/v1/ingredients/",
        json={"name": f"Menu Item Ingredient {marker}"},
    )
    allergen = client.post(
        "/api/v1/allergens/",
        json={"name": f"Menu Item Allergen {marker}"},
    )
    assert category.status_code == 201
    assert ingredient.status_code == 201
    assert allergen.status_code == 201
    return category.json()["id"], ingredient.json()["id"], allergen.json()["id"]


def test_menu_item_create_list_get_patch_delete_with_relationships(
    client,
    db_session,
):
    category_id, ingredient_id, allergen_id = _create_prerequisites(client)
    name = f"Integration Menu Item {uuid4().hex}"
    created = client.post(
        BASE_URL,
        json={
            "category_id": category_id,
            "name": name,
            "description": "Test dish",
            "price": "12.50",
            "ingredient_ids": [ingredient_id],
            "allergen_ids": [allergen_id],
        },
    )

    assert created.status_code == 201
    menu_item = created.json()
    assert set(menu_item) == {
        "id",
        "slug",
        "category_id",
        "name",
        "description",
        "price",
        "image_url",
        "is_available",
        "preparation_time",
        "created_at",
    }
    assert menu_item["slug"] is None
    assert menu_item["category_id"] == category_id
    assert menu_item["name"] == name
    assert Decimal(str(menu_item["price"])) == Decimal("12.50")
    assert menu_item["is_available"] is True

    from app.models.menu_item import MenuItem

    stored_item = db_session.get(MenuItem, menu_item["id"])
    assert stored_item is not None
    assert [item.id for item in stored_item.ingredients] == [ingredient_id]
    assert [item.id for item in stored_item.allergens] == [allergen_id]

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == menu_item["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{menu_item['id']}")
    assert fetched.status_code == 200
    fetched_item = fetched.json()
    assert fetched_item["id"] == menu_item["id"]
    assert fetched_item["category_id"] == category_id
    assert fetched_item["name"] == name
    assert fetched_item["description"] == "Test dish"
    assert Decimal(str(fetched_item["price"])) == Decimal("12.50")
    assert fetched_item["image_url"] is None
    assert fetched_item["is_available"] is True
    assert fetched_item["preparation_time"] is None
    assert fetched_item["created_at"] == menu_item["created_at"]

    updated = client.patch(
        f"{BASE_URL}{menu_item['id']}",
        json={
            "name": f"Updated Menu Item {uuid4().hex}",
            "price": "14.75",
            "is_available": False,
        },
    )
    assert updated.status_code == 200
    assert Decimal(str(updated.json()["price"])) == Decimal("14.75")
    assert updated.json()["is_available"] is False

    deleted = client.delete(f"{BASE_URL}{menu_item['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{menu_item['id']}").status_code == 404


def test_menu_item_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={
            "category_id": 1,
            "name": "   ",
            "price": "0",
        },
    )
    assert invalid.status_code == 422


def test_menu_item_patch_invalid_price_returns_422(client):
    category_id, _, _ = _create_prerequisites(client)
    created = client.post(
        BASE_URL,
        json={
            "category_id": category_id,
            "name": f"Invalid PATCH Price Item {uuid4().hex}",
            "description": "Original description",
            "price": "12.50",
        },
    )
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"price": "0"},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_menu_item_missing_related_records_return_404(client):
    category_id, ingredient_id, allergen_id = _create_prerequisites(client)
    base_payload = {
        "name": f"Invalid Relation Item {uuid4().hex}",
        "price": "5.00",
    }

    missing_category = client.post(
        BASE_URL,
        json={**base_payload, "category_id": MISSING_ID},
    )
    assert missing_category.status_code == 404

    missing_ingredient = client.post(
        BASE_URL,
        json={
            **base_payload,
            "category_id": category_id,
            "ingredient_ids": [MISSING_ID],
            "allergen_ids": [allergen_id],
        },
    )
    assert missing_ingredient.status_code == 404

    missing_allergen = client.post(
        BASE_URL,
        json={
            **base_payload,
            "category_id": category_id,
            "ingredient_ids": [ingredient_id],
            "allergen_ids": [MISSING_ID],
        },
    )
    assert missing_allergen.status_code == 404


def test_missing_menu_item_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"name": "Missing"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_menu_item_patch_missing_related_records_returns_404(client):
    marker = uuid4().hex
    category = client.post(
        "/api/v1/categories/",
        json={"name": f"Patch Relationship Category {marker}"},
    )
    assert category.status_code == 201

    menu_item = client.post(
        BASE_URL,
        json={
            "category_id": category.json()["id"],
            "name": f"Patch Relationship Item {marker}",
            "description": "Original description",
            "price": "12.50",
        },
    )
    assert menu_item.status_code == 201
    original = menu_item.json()

    invalid_updates = (
        ({"category_id": MISSING_ID}, "Category not found"),
        ({"ingredient_ids": [MISSING_ID]}, "One or more ingredients not found"),
        ({"allergen_ids": [MISSING_ID]}, "One or more allergens not found"),
    )
    for payload, expected_detail in invalid_updates:
        updated = client.patch(
            f"{BASE_URL}{original['id']}",
            json=payload,
        )
        assert updated.status_code == 404
        assert updated.json()["detail"] == expected_detail

        fetched = client.get(f"{BASE_URL}{original['id']}")
        assert fetched.status_code == 200
        assert fetched.json()["id"] == original["id"]
        assert fetched.json()["category_id"] == original["category_id"]
        assert fetched.json()["name"] == original["name"]
        assert fetched.json()["description"] == original["description"]
        assert Decimal(str(fetched.json()["price"])) == Decimal(
            str(original["price"])
        )
