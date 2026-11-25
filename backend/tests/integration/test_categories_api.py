from uuid import uuid4


BASE_URL = "/api/v1/categories/"
MISSING_ID = 2_147_483_647


def test_category_create_list_get_patch_delete(client):
    unique_name = f"Integration Category {uuid4().hex}"
    created = client.post(
        BASE_URL,
        json={"name": unique_name, "description": "Before update"},
    )

    assert created.status_code == 201
    category = created.json()
    assert category == {
        "id": category["id"],
        "name": unique_name,
        "description": "Before update",
        "image_url": None,
        "is_active": True,
    }

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == category["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{category['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == category

    updated = client.patch(
        f"{BASE_URL}{category['id']}",
        json={"description": "After update", "is_active": False},
    )
    assert updated.status_code == 200
    assert updated.json()["description"] == "After update"
    assert updated.json()["is_active"] is False

    deleted = client.delete(f"{BASE_URL}{category['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{category['id']}").status_code == 404


def test_category_validation_returns_422(client):
    blank_name = client.post(BASE_URL, json={"name": "   "})
    assert blank_name.status_code == 422

    invalid_image_url = client.post(
        BASE_URL,
        json={"name": f"Invalid URL {uuid4().hex}", "image_url": "not-a-url"},
    )
    assert invalid_image_url.status_code == 422


def test_category_duplicate_create_and_update_return_409(client):
    unique_name = f"Duplicate Category {uuid4().hex}"
    first = client.post(BASE_URL, json={"name": unique_name})
    second = client.post(
        BASE_URL,
        json={"name": f"Other Category {uuid4().hex}"},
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


def test_missing_category_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"description": "Missing"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_category_patch_validation_returns_422(client):
    name = f"Patch Validation Category {uuid4().hex}"
    category = client.post(BASE_URL, json={"name": name})
    assert category.status_code == 201

    invalid_update = client.patch(
        f"{BASE_URL}{category.json()['id']}",
        json={"image_url": "not-a-url"},
    )
    assert invalid_update.status_code == 422

    unchanged_category = client.get(f"{BASE_URL}{category.json()['id']}")
    assert unchanged_category.status_code == 200
    assert unchanged_category.json()["name"] == name
    assert unchanged_category.json()["image_url"] is None
