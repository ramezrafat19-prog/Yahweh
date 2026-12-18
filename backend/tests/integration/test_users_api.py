from uuid import uuid4

from pwdlib import PasswordHash

from integration.auth_helpers import (
    authenticate_user,
    create_authenticated_admin,
)
from integration.order_helpers import create_menu_item, order_payload

BASE_URL = "/api/v1/users/"
MISSING_ID = 2_147_483_647


def _user_payload():
    marker = uuid4().hex
    return {
        "full_name": f"Integration User {marker}",
        "email": f"integration-{marker}@example.test",
        "phone": "+1-555-0100",
        "password": f"test-only-password-{marker}",
    }


def _create_user(client):
    return create_authenticated_admin(client, _user_payload())


def test_user_create_list_get_patch_delete(client, db_session):
    payload = _user_payload()
    payload["role"] = "admin"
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

    authenticate_user(client, payload["email"], payload["password"])

    from app.models.user import User

    stored_user = db_session.get(User, user["id"])
    assert stored_user is not None
    assert stored_user.role == "customer"
    assert stored_user.password_hash.startswith("$argon2id$")
    assert PasswordHash.recommended().verify(
        payload["password"],
        stored_user.password_hash,
    )
    assert client.get("/api/v1/categories/").status_code == 200
    denied_category_create = client.post(
        "/api/v1/categories/",
        json={"name": f"Customer Cannot Create {uuid4().hex}"},
    )
    assert denied_category_create.status_code == 403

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
            "is_active": True,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Integration User"
    assert updated.json()["email"] == payload["email"]
    assert updated.json()["phone"] is None
    assert updated.json()["is_active"] is True
    assert "password_hash" not in updated.json()

    deleted = client.delete(f"{BASE_URL}{user['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{user['id']}").status_code == 401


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

    authenticate_user(
        client,
        second_payload["email"],
        second_payload["password"],
    )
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


def test_user_endpoints_are_scoped_to_authenticated_account(client):
    first_user = _create_user(client)
    second_user = _create_user(client)

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [second_user["id"]]

    first_user_url = f"{BASE_URL}{first_user['id']}"
    assert client.get(first_user_url).status_code == 404
    assert client.patch(first_user_url, json={"full_name": "Changed"}).status_code == 404
    assert client.delete(first_user_url).status_code == 404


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
    menu_item = create_menu_item(client)
    order = client.post(
        "/api/v1/orders/",
        json=order_payload(
            [{"menu_item_id": menu_item["id"], "quantity": 1}]
        ),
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


def test_login_rejects_invalid_password(client):
    user = _create_user(client)
    invalid_login = client.post(
        "/api/v1/auth/token",
        json={
            "email": user["email"],
            "password": "incorrect-password",
        },
    )
    assert invalid_login.status_code == 401


def test_inactive_user_token_is_rejected(client):
    user = _create_user(client)
    deactivated = client.patch(
        f"{BASE_URL}{user['id']}",
        json={"is_active": False},
    )
    assert deactivated.status_code == 200
    assert client.get(f"{BASE_URL}{user['id']}").status_code == 401


def test_protected_versioned_api_requires_bearer_authentication(client):
    authorization = client.headers.pop("Authorization")
    try:
        paths = (
            "/api/v1/users/",
            "/api/v1/addresses/",
            "/api/v1/allergens/",
            "/api/v1/ingredients/",
            "/api/v1/restaurant-tables/",
            "/api/v1/reservations/",
            "/api/v1/orders/",
            "/api/v1/order-items/",
            "/api/v1/payments/",
            "/api/v1/documents/",
            "/api/v1/chunks/",
            "/api/v1/conversations/",
            "/api/v1/messages/",
        )
        for path in paths:
            response = client.get(path)
            assert response.status_code == 401, path
    finally:
        client.headers["Authorization"] = authorization
