from uuid import uuid4


BASE_URL = "/api/v1/ingredients/"
MISSING_ID = 2_147_483_647


def test_ingredient_create_list_get_patch_delete(client):
    unique_name = f"Integration Ingredient {uuid4().hex}"
    created = client.post(
        BASE_URL,
        json={"name": unique_name, "description": "Before update"},
    )

    assert created.status_code == 201
    ingredient = created.json()
    assert ingredient == {
        "id": ingredient["id"],
        "name": unique_name,
        "description": "Before update",
    }

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == ingredient["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{ingredient['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == ingredient

    updated = client.patch(
        f"{BASE_URL}{ingredient['id']}",
        json={"description": "After update"},
    )
    assert updated.status_code == 200
    assert updated.json()["description"] == "After update"

    deleted = client.delete(f"{BASE_URL}{ingredient['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{ingredient['id']}").status_code == 404


def test_ingredient_validation_returns_422(client):
    blank_name = client.post(BASE_URL, json={"name": "   "})
    assert blank_name.status_code == 422


def test_ingredient_duplicate_create_and_update_return_409(client):
    unique_name = f"Duplicate Ingredient {uuid4().hex}"
    first = client.post(BASE_URL, json={"name": unique_name})
    second = client.post(
        BASE_URL,
        json={"name": f"Other Ingredient {uuid4().hex}"},
    )
    assert first.status_code == 201
    assert second.status_code == 201

    duplicate_create = client.post(BASE_URL, json={"name": unique_name})
    assert duplicate_create.status_code == 409

    duplicate_update = client.patch(
        f"{BASE_URL}{second.json()['id']}",
        json={"name": unique_name},
    )
    assert duplicate_update.status_code == 409


def test_missing_ingredient_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"description": "Missing"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_ingredient_patch_validation_returns_422(client):
    name = f"Patch Validation Ingredient {uuid4().hex}"
    ingredient = client.post(BASE_URL, json={"name": name})
    assert ingredient.status_code == 201

    invalid_update = client.patch(
        f"{BASE_URL}{ingredient.json()['id']}",
        json={"name": "   "},
    )
    assert invalid_update.status_code == 422

    unchanged_ingredient = client.get(f"{BASE_URL}{ingredient.json()['id']}")
    assert unchanged_ingredient.status_code == 200
    assert unchanged_ingredient.json()["name"] == name
