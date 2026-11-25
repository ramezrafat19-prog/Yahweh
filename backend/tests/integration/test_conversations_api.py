from uuid import uuid4


BASE_URL = "/api/v1/conversations/"
MISSING_ID = 2_147_483_647


def _create_user(client):
    marker = uuid4().hex
    response = client.post(
        "/api/v1/users/",
        json={
            "full_name": f"Conversation Test User {marker}",
            "email": f"conversation-{marker}@example.test",
            "password_hash": f"test-only-hash-{marker}",
        },
    )
    assert response.status_code == 201
    return response.json()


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
