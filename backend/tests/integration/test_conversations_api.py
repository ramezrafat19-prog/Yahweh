from uuid import uuid4

from integration.auth_helpers import create_authenticated_admin

BASE_URL = "/api/v1/conversations/"
MISSING_ID = 2_147_483_647


def _create_user(client):
    marker = uuid4().hex
    return create_authenticated_admin(
        client,
        {
            "full_name": f"Conversation Test User {marker}",
            "email": f"conversation-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )


def test_conversation_create_list_get_patch_delete(client):
    user = _create_user(client)
    title = f"Integration Conversation {uuid4().hex}"
    created = client.post(
        BASE_URL,
        json={"user_id": user["id"], "title": title},
    )

    assert created.status_code == 201
    conversation = created.json()
    assert set(conversation) == {
        "id",
        "user_id",
        "title",
        "created_at",
        "updated_at",
    }
    assert conversation["user_id"] == user["id"]
    assert conversation["title"] == title

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == conversation["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{conversation['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == conversation

    updated = client.patch(
        f"{BASE_URL}{conversation['id']}",
        json={"title": "Updated Integration Conversation"},
    )
    assert updated.status_code == 200
    assert updated.json()["user_id"] == user["id"]
    assert updated.json()["title"] == "Updated Integration Conversation"

    deleted = client.delete(f"{BASE_URL}{conversation['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{conversation['id']}").status_code == 404


def test_conversation_validation_returns_422(client):
    invalid_user_id = client.post(
        BASE_URL,
        json={"user_id": 0, "title": "Invalid Conversation"},
    )
    assert invalid_user_id.status_code == 422

    user = _create_user(client)
    overlong_title = client.post(
        BASE_URL,
        json={"user_id": user["id"], "title": "x" * 256},
    )
    assert overlong_title.status_code == 422


def test_conversation_patch_oversized_title_returns_422(client):
    user = _create_user(client)
    created = client.post(
        BASE_URL,
        json={"user_id": user["id"], "title": f"Patch Validation {uuid4().hex}"},
    )
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"title": "x" * 256},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_conversation_missing_user_reference_returns_422(client):
    user = _create_user(client)
    missing_user = client.post(
        BASE_URL,
        json={"user_id": MISSING_ID, "title": "Missing User Conversation"},
    )
    assert missing_user.status_code == 422
    assert missing_user.json()["detail"] == "User not found"

    conversation = client.post(
        BASE_URL,
        json={"user_id": user["id"], "title": "Valid Conversation"},
    )
    assert conversation.status_code == 201

    missing_user_update = client.patch(
        f"{BASE_URL}{conversation.json()['id']}",
        json={"user_id": MISSING_ID},
    )
    assert missing_user_update.status_code == 422
    assert missing_user_update.json()["detail"] == "User not found"


def test_missing_conversation_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"title": "Missing Conversation"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_conversation_and_message_access_is_scoped_to_user(client):
    user = _create_user(client)
    conversation = client.post(
        BASE_URL,
        json={"user_id": user["id"], "title": "Private conversation"},
    )
    assert conversation.status_code == 201
    message = client.post(
        "/api/v1/messages/",
        json={
            "conversation_id": conversation.json()["id"],
            "role": "user",
            "content": "Private message",
        },
    )
    assert message.status_code == 201

    other_user = _create_user(client)
    conversation_url = f"{BASE_URL}{conversation.json()['id']}"
    message_url = f"/api/v1/messages/{message.json()['id']}"
    foreign_message = client.post(
        "/api/v1/messages/",
        json={
            "conversation_id": conversation.json()["id"],
            "role": "user",
            "content": "Attempt to write to another users conversation",
        },
    )
    assert foreign_message.status_code == 404
    assert client.get(BASE_URL).json() == []
    assert client.get(conversation_url).status_code == 404
    assert client.patch(conversation_url, json={"title": "Changed"}).status_code == 404
    assert client.delete(conversation_url).status_code == 404
    assert client.get("/api/v1/messages/").json() == []
    assert client.get(message_url).status_code == 404
    assert client.patch(message_url, json={"content": "Changed"}).status_code == 404
    assert client.delete(message_url).status_code == 404
    own_conversation = client.post(
        BASE_URL,
        json={"user_id": other_user["id"], "title": "Own conversation"},
    )
    assert own_conversation.status_code == 201


def test_deleting_conversation_removes_its_messages(client):
    user = _create_user(client)
    conversation = client.post(
        BASE_URL,
        json={"user_id": user["id"], "title": "Conversation With Message"},
    )
    assert conversation.status_code == 201

    message = client.post(
        "/api/v1/messages/",
        json={
            "conversation_id": conversation.json()["id"],
            "role": "user",
            "content": "Message created through the API",
        },
    )
    assert message.status_code == 201

    deleted = client.delete(f"{BASE_URL}{conversation.json()['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/messages/{message.json()['id']}").status_code == 404
