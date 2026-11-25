from uuid import uuid4


BASE_URL = "/api/v1/addresses/"
MISSING_ID = 2_147_483_647


def _create_user(client):
    marker = uuid4().hex
    response = client.post(
        "/api/v1/users/",
        json={
            "full_name": f"Address Test User {marker}",
            "email": f"address-{marker}@example.test",
            "password_hash": f"test-only-hash-{marker}",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_address_create_list_get_patch_delete(client):
    user = _create_user(client)
    created = client.post(
        BASE_URL,
        json={
            "user_id": user["id"],
            "label": "Home",
            "city": "Test City",
            "street": "First Street",
            "building": "12A",
            "details": "Near the park",
            "is_default": True,
        },
    )

    assert created.status_code == 201
    address = created.json()
    assert address == {
        "id": address["id"],
        "user_id": user["id"],
        "label": "Home",
        "city": "Test City",
        "street": "First Street",
        "building": "12A",
        "details": "Near the park",
        "is_default": True,
    }

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == address["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{address['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == address

    updated = client.patch(
        f"{BASE_URL}{address['id']}",
        json={
            "label": "Work",
            "city": "Updated City",
            "is_default": False,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["user_id"] == user["id"]
    assert updated.json()["label"] == "Work"
    assert updated.json()["city"] == "Updated City"
    assert updated.json()["is_default"] is False

    deleted = client.delete(f"{BASE_URL}{address['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{address['id']}").status_code == 404


def test_address_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={
            "user_id": 0,
            "label": "Home",
            "city": "Test City",
            "street": "Test Street",
        },
    )
    assert invalid.status_code == 422

    blank_label = client.post(
        BASE_URL,
        json={
            "user_id": 1,
            "label": "   ",
            "city": "Test City",
            "street": "Test Street",
        },
    )
    assert blank_label.status_code == 422


def test_address_missing_user_reference_returns_422(client):
    missing_user = client.post(
        BASE_URL,
        json={
            "user_id": MISSING_ID,
            "label": "Home",
            "city": "Test City",
            "street": "Test Street",
        },
    )

    assert missing_user.status_code == 422
    assert missing_user.json()["detail"] == "User not found"


def test_missing_address_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"label": "Updated"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_address_with_order_cannot_be_deleted(client):
    user = _create_user(client)
    address = client.post(
        BASE_URL,
        json={
            "user_id": user["id"],
            "label": "Order Address",
            "city": "Test City",
            "street": "Order Street",
        },
    )
    assert address.status_code == 201

    order = client.post(
        "/api/v1/orders/",
        json={
            "user_id": user["id"],
            "address_id": address.json()["id"],
            "subtotal": "25.50",
            "delivery_fee": "0.00",
            "total": "25.50",
        },
    )
    assert order.status_code == 201

    deleted = client.delete(f"{BASE_URL}{address.json()['id']}")
    assert deleted.status_code == 409

    retained_address = client.get(f"{BASE_URL}{address.json()['id']}")
    assert retained_address.status_code == 200
    assert retained_address.json()["id"] == address.json()["id"]


def test_address_patch_validation_returns_422(client):
    user = _create_user(client)
    address = client.post(
        BASE_URL,
        json={
            "user_id": user["id"],
            "label": "Home",
            "city": "Test City",
            "street": "Test Street",
        },
    )
    assert address.status_code == 201

    invalid_update = client.patch(
        f"{BASE_URL}{address.json()['id']}",
        json={"label": "   "},
    )
    assert invalid_update.status_code == 422

    unchanged_address = client.get(f"{BASE_URL}{address.json()['id']}")
    assert unchanged_address.status_code == 200
    assert unchanged_address.json()["label"] == "Home"
    assert unchanged_address.json()["city"] == "Test City"
