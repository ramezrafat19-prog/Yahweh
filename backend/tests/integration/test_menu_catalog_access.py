from uuid import uuid4


MENU_ITEMS_URL = "/api/v1/menu-items/"
CATEGORIES_URL = "/api/v1/categories/"
MISSING_ID = 2_147_483_647


def test_menu_catalog_reads_are_public_and_mutations_require_authentication(client):
    authorization = client.headers.pop("Authorization", None)
    try:
        assert client.get(MENU_ITEMS_URL).status_code == 200
        assert client.get(CATEGORIES_URL).status_code == 200
        assert client.get(f"{MENU_ITEMS_URL}{MISSING_ID}").status_code == 404
        assert client.get(f"{CATEGORIES_URL}{MISSING_ID}").status_code == 404

        assert client.post(
            CATEGORIES_URL,
            json={"name": f"Unauthenticated Category {uuid4().hex}"},
        ).status_code == 401
        assert client.patch(
            f"{CATEGORIES_URL}{MISSING_ID}",
            json={"name": "Unauthorized"},
        ).status_code == 401
        assert client.delete(f"{CATEGORIES_URL}{MISSING_ID}").status_code == 401

        assert client.post(
            MENU_ITEMS_URL,
            json={"category_id": 1, "name": "Unauthorized", "price": "1.00"},
        ).status_code == 401
        assert client.patch(
            f"{MENU_ITEMS_URL}{MISSING_ID}",
            json={"name": "Unauthorized"},
        ).status_code == 401
        assert client.delete(f"{MENU_ITEMS_URL}{MISSING_ID}").status_code == 401
    finally:
        if authorization is not None:
            client.headers["Authorization"] = authorization


def test_authenticated_non_admin_cannot_mutate_menu_catalog(client):
    marker = uuid4().hex
    credentials = {
        "full_name": "Menu Catalog User",
        "email": f"menu-user-{marker}@example.test",
        "password": f"test-only-password-{marker}",
    }
    registration = client.post("/api/v1/users/", json=credentials)
    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/token",
        json={"email": credentials["email"], "password": credentials["password"]},
    )
    assert login.status_code == 200
    admin_authorization = client.headers["Authorization"]
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    try:
        assert client.get(MENU_ITEMS_URL).status_code == 200
        assert client.get(CATEGORIES_URL).status_code == 200
        assert client.post(
            CATEGORIES_URL,
            json={"name": f"Forbidden Category {marker}"},
        ).status_code == 403
        assert client.patch(
            f"{CATEGORIES_URL}{MISSING_ID}",
            json={"name": "Forbidden"},
        ).status_code == 403
        assert client.delete(f"{CATEGORIES_URL}{MISSING_ID}").status_code == 403

        menu_item = {
            "category_id": 1,
            "name": f"Forbidden Menu Item {marker}",
            "price": "1.00",
        }
        assert client.post(MENU_ITEMS_URL, json=menu_item).status_code == 403
        assert client.patch(
            f"{MENU_ITEMS_URL}{MISSING_ID}",
            json={"name": "Forbidden"},
        ).status_code == 403
        assert client.delete(f"{MENU_ITEMS_URL}{MISSING_ID}").status_code == 403
    finally:
        client.headers["Authorization"] = admin_authorization
