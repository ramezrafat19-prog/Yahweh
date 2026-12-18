from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User


def authenticate_user(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/token",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"


def create_authenticated_admin(
    client: TestClient,
    payload: dict[str, Any],
) -> dict[str, Any]:
    response = client.post("/api/v1/users/", json=payload)
    assert response.status_code == 201
    user = response.json()
    user["_test_password"] = payload["password"]
    db_session: Session = getattr(client, "test_db_session")
    registered_user = db_session.get(User, user["id"])
    assert registered_user is not None
    registered_user.role = "admin"
    db_session.flush()
    authenticate_user(client, user["email"], payload["password"])
    return user


def authenticate_as_user(client: TestClient, user: dict[str, Any]) -> None:
    authenticate_user(client, user["email"], user["_test_password"])
