from uuid import uuid4

from integration.auth_helpers import create_authenticated_admin

BASE_URL = "/api/v1/restaurant-tables/"
MISSING_ID = 2_147_483_647


def _table_number():
    return 1_000_000 + uuid4().int % 1_000_000_000


def _create_user(client):
    marker = uuid4().hex
    return create_authenticated_admin(
        client,
        {
            "full_name": f"Table Test User {marker}",
            "email": f"table-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )


def test_restaurant_table_create_list_get_patch_delete(client):
    table_number = _table_number()
    created = client.post(
        BASE_URL,
        json={
            "table_number": table_number,
            "capacity": 4,
            "location": "Patio",
        },
    )

    assert created.status_code == 201
    table = created.json()
    assert table == {
        "id": table["id"],
        "table_number": table_number,
        "capacity": 4,
        "location": "Patio",
        "is_active": True,
    }

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == table["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{table['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == table

    updated_number = _table_number()
    updated = client.patch(
        f"{BASE_URL}{table['id']}",
        json={
            "table_number": updated_number,
            "capacity": 6,
            "location": "Updated Patio",
            "is_active": False,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["table_number"] == updated_number
    assert updated.json()["capacity"] == 6
    assert updated.json()["location"] == "Updated Patio"
    assert updated.json()["is_active"] is False

    deleted = client.delete(f"{BASE_URL}{table['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{table['id']}").status_code == 404


def test_restaurant_table_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={"table_number": 0, "capacity": 0},
    )
    assert invalid.status_code == 422


def test_restaurant_table_patch_invalid_capacity_returns_422(client):
    created = client.post(
        BASE_URL,
        json={
            "table_number": _table_number(),
            "capacity": 4,
            "location": "Patch Validation Patio",
        },
    )
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"capacity": 0},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_restaurant_table_duplicate_number_create_and_update_return_409(client):
    first_number = _table_number()
    first = client.post(
        BASE_URL,
        json={"table_number": first_number, "capacity": 2},
    )
    second = client.post(
        BASE_URL,
        json={"table_number": _table_number(), "capacity": 3},
    )
    assert first.status_code == 201
    assert second.status_code == 201

    duplicate_create = client.post(
        BASE_URL,
        json={"table_number": first_number, "capacity": 4},
    )
    assert duplicate_create.status_code == 409

    duplicate_update = client.patch(
        f"{BASE_URL}{second.json()['id']}",
        json={"table_number": first_number},
    )
    assert duplicate_update.status_code == 409


def test_missing_restaurant_table_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"capacity": 4},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_restaurant_table_with_reservation_cannot_be_deleted(client):
    user = _create_user(client)
    table = client.post(
        BASE_URL,
        json={"table_number": _table_number(), "capacity": 4},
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

    deleted = client.delete(f"{BASE_URL}{table.json()['id']}")
    assert deleted.status_code == 409
    assert client.get(f"{BASE_URL}{table.json()['id']}").status_code == 200
