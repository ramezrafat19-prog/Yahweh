from uuid import uuid4


BASE_URL = "/api/v1/users/"
MISSING_ID = 2_147_483_647


def _user_payload():
    marker = uuid4().hex
    return {
        "full_name": f"Integration User {marker}",
        "email": f"integration-{marker}@example.test",
        "phone": "+1-555-0100",
        "password_hash": f"test-only-hash-{marker}",
    }


def _create_user(client):
    response = client.post(BASE_URL, json=_user_payload())
    assert response.status_code == 201
    return response.json()


def test_user_create_list_get_patch_delete(client):
    payload = _user_payload()
    created = client.post(BASE_URL, json=payload)

    assert created.status_code == 201
    user = created.json()
    assert set(user) == {
        "id",
        "full_name",
        "email",
        "phone",
        "is_active",
        "created_at",
    }
    assert user["full_name"] == payload["full_name"]
    assert user["email"] == payload["email"]
    assert user["phone"] == payload["phone"]
    assert user["is_active"] is True
    assert "password_hash" not in user
    assert "password" not in user

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == user["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{user['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == user

    updated = client.patch(
        f"{BASE_URL}{user['id']}",
        json={
            "full_name": "Updated Integration User",
            "email": payload["email"].upper(),
            "phone": None,
            "is_active": False,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Integration User"
    assert updated.json()["email"] == payload["email"]
    assert updated.json()["phone"] is None
    assert updated.json()["is_active"] is False
    assert "password_hash" not in updated.json()

    deleted = client.delete(f"{BASE_URL}{user['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{user['id']}").status_code == 404


def test_user_validation_returns_422(client):
    invalid_name = client.post(
        BASE_URL,
        json={
            **_user_payload(),
            "full_name": "   ",
        },
    )
    assert invalid_name.status_code == 422

    invalid_email = client.post(
        BASE_URL,
        json={
            **_user_payload(),
            "email": "not-an-email",
        },
    )
    assert invalid_email.status_code == 422


def test_user_duplicate_email_create_and_update_return_409(client):
    first_payload = _user_payload()
    second_payload = _user_payload()
    first = client.post(BASE_URL, json=first_payload)
    second = client.post(BASE_URL, json=second_payload)
    assert first.status_code == 201
    assert second.status_code == 201

    duplicate_create = client.post(
        BASE_URL,
        json={
            **_user_payload(),
            "email": first_payload["email"].upper(),
        },
    )
    assert duplicate_create.status_code == 409

    duplicate_update = client.patch(
        f"{BASE_URL}{second.json()['id']}",
        json={"email": first_payload["email"].upper()},
    )
    assert duplicate_update.status_code == 409


def test_missing_user_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"full_name": "Missing User"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_user_with_address_cannot_be_deleted(client):
    user = _create_user(client)
    address = client.post(
        "/api/v1/addresses/",
        json={
            "user_id": user["id"],
            "label": "Home",
            "city": "Test City",
            "street": "Test Street",
        },
    )
    assert address.status_code == 201

    deleted = client.delete(f"{BASE_URL}{user['id']}")
    assert deleted.status_code == 409
    assert client.get(f"{BASE_URL}{user['id']}").status_code == 200


def test_user_with_order_cannot_be_deleted(client):
    user = _create_user(client)
    order = client.post(
        "/api/v1/orders/",
        json={
            "user_id": user["id"],
            "subtotal": "18.00",
            "delivery_fee": "0.00",
            "total": "18.00",
        },
    )
    assert order.status_code == 201

    deleted = client.delete(f"{BASE_URL}{user['id']}")
    assert deleted.status_code == 409
    assert client.get(f"{BASE_URL}{user['id']}").status_code == 200


def test_user_with_reservation_cannot_be_deleted(client):
    user = _create_user(client)
    table = client.post(
        "/api/v1/restaurant-tables/",
        json={
            "table_number": 1_000_000 + uuid4().int % 1_000_000_000,
            "capacity": 4,
        },
    )
    assert table.status_code == 201

    reservation = client.post(
        "/api/v1/reservations/",
        json={
            "user_id": user["id"],
            "table_id": table.json()["id"],
            "reservation_date": "2032-05-04T18:30:00+00:00",
            "guests_count": 2,
        },
    )
    assert reservation.status_code == 201

    deleted = client.delete(f"{BASE_URL}{user['id']}")
    assert deleted.status_code == 409
    assert client.get(f"{BASE_URL}{user['id']}").status_code == 200


def test_user_with_conversation_cannot_be_deleted(client):
    user = _create_user(client)
    conversation = client.post(
        "/api/v1/conversations/",
        json={
            "user_id": user["id"],
            "title": f"User Dependency Conversation {uuid4().hex}",
        },
    )
    assert conversation.status_code == 201

    deleted = client.delete(f"{BASE_URL}{user['id']}")
    assert deleted.status_code == 409
    assert client.get(f"{BASE_URL}{user['id']}").status_code == 200


def test_user_patch_validation_returns_422(client):
    user = _create_user(client)
    invalid_update = client.patch(
        f"{BASE_URL}{user['id']}",
        json={"full_name": "   "},
    )

    assert invalid_update.status_code == 422

    unchanged_user = client.get(f"{BASE_URL}{user['id']}")
    assert unchanged_user.status_code == 200
    assert unchanged_user.json()["full_name"] == user["full_name"]
