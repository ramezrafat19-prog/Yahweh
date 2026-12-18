from uuid import uuid4

from integration.auth_helpers import create_authenticated_admin

BASE_URL = "/api/v1/reservations/"
MISSING_ID = 2_147_483_647


def _create_user(client):
    marker = uuid4().hex
    return create_authenticated_admin(
        client,
        {
            "full_name": f"Reservation Test User {marker}",
            "email": f"reservation-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )


def _create_table(client):
    table_number = 1_000_000 + uuid4().int % 1_000_000_000
    response = client.post(
        "/api/v1/restaurant-tables/",
        json={"table_number": table_number, "capacity": 4},
    )
    assert response.status_code == 201
    return response.json()


def _reservation_payload(user_id, table_id):
    return {
        "user_id": user_id,
        "table_id": table_id,
        "reservation_date": "2032-05-04T18:30:00+00:00",
        "guests_count": 2,
        "status": "pending",
        "notes": "Integration test reservation",
    }


def test_reservation_create_list_get_patch_delete(client):
    user = _create_user(client)
    table = _create_table(client)
    created = client.post(
        BASE_URL,
        json=_reservation_payload(user["id"], table["id"]),
    )

    assert created.status_code == 201
    reservation = created.json()
    assert set(reservation) == {
        "id",
        "user_id",
        "table_id",
        "reservation_date",
        "guests_count",
        "status",
        "notes",
        "created_at",
    }
    assert reservation["user_id"] == user["id"]
    assert reservation["table_id"] == table["id"]
    assert reservation["guests_count"] == 2
    assert reservation["status"] == "pending"
    assert reservation["notes"] == "Integration test reservation"

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == reservation["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{reservation['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == reservation

    updated = client.patch(
        f"{BASE_URL}{reservation['id']}",
        json={
            "reservation_date": "2032-05-05T19:00:00+00:00",
            "guests_count": 3,
            "status": "confirmed",
            "notes": "Updated integration reservation",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["user_id"] == user["id"]
    assert updated.json()["table_id"] == table["id"]
    assert updated.json()["guests_count"] == 3
    assert updated.json()["status"] == "confirmed"
    assert updated.json()["notes"] == "Updated integration reservation"

    deleted = client.delete(f"{BASE_URL}{reservation['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{reservation['id']}").status_code == 404


def test_reservation_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={
            "user_id": 1,
            "table_id": 1,
            "reservation_date": "not-a-date",
            "guests_count": 0,
        },
    )
    assert invalid.status_code == 422


def test_reservation_patch_invalid_guests_count_returns_422(client):
    user = _create_user(client)
    table = _create_table(client)
    created = client.post(
        BASE_URL,
        json=_reservation_payload(user["id"], table["id"]),
    )
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"guests_count": 0},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_reservation_missing_user_or_table_reference_returns_422(client):
    user = _create_user(client)
    table = _create_table(client)
    payload = _reservation_payload(user["id"], table["id"])

    missing_user = client.post(
        BASE_URL,
        json={**payload, "user_id": MISSING_ID},
    )
    assert missing_user.status_code == 422
    assert missing_user.json()["detail"] == "User not found"

    missing_table = client.post(
        BASE_URL,
        json={**payload, "table_id": MISSING_ID},
    )
    assert missing_table.status_code == 422
    assert missing_table.json()["detail"] == "Restaurant table not found"

    created = client.post(BASE_URL, json=payload)
    assert created.status_code == 201

    missing_user_update = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"user_id": MISSING_ID},
    )
    assert missing_user_update.status_code == 422
    assert missing_user_update.json()["detail"] == "User not found"

    missing_table_update = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"table_id": MISSING_ID},
    )
    assert missing_table_update.status_code == 422
    assert missing_table_update.json()["detail"] == "Restaurant table not found"


def test_missing_reservation_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"guests_count": 3},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_reservation_access_is_scoped_to_authenticated_user(client):
    user = _create_user(client)
    table = _create_table(client)
    reservation = client.post(
        BASE_URL,
        json=_reservation_payload(user["id"], table["id"]),
    )
    assert reservation.status_code == 201

    other_user = _create_user(client)
    reservation_url = f"{BASE_URL}{reservation.json()['id']}"
    assert client.get(BASE_URL).json() == []
    assert client.get(reservation_url).status_code == 404
    assert client.patch(reservation_url, json={"notes": "Changed"}).status_code == 404
    assert client.delete(reservation_url).status_code == 404
    foreign_reservation = client.post(
        BASE_URL,
        json=_reservation_payload(user["id"], table["id"]),
    )
    assert foreign_reservation.status_code == 404
    own_reservation = client.post(
        BASE_URL,
        json=_reservation_payload(other_user["id"], table["id"]),
    )
    assert own_reservation.status_code == 201
