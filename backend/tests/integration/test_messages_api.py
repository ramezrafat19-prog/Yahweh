from uuid import uuid4

from integration.auth_helpers import create_authenticated_admin

BASE_URL = "/api/v1/messages/"
MISSING_ID = 2_147_483_647


def _create_conversation(client):
    marker = uuid4().hex
    user = create_authenticated_admin(
        client,
        {
            "full_name": f"Message Test User {marker}",
            "email": f"message-{marker}@example.test",
            "password": f"test-only-password-{marker}",
        },
    )

    conversation = client.post(
        "/api/v1/conversations/",
        json={
            "user_id": user["id"],
            "title": f"Message Test Conversation {marker}",
        },
    )
    assert conversation.status_code == 201
    return conversation.json()


def test_message_create_list_get_patch_delete_with_conversation(client):
    conversation = _create_conversation(client)
    created = client.post(
        BASE_URL,
        json={
            "conversation_id": conversation["id"],
            "role": "user",
            "content": "First integration message",
        },
    )

    assert created.status_code == 201
    message = created.json()
    assert set(message) == {
        "id",
        "conversation_id",
        "role",
        "content",
        "created_at",
    }
    assert message["conversation_id"] == conversation["id"]
    assert message["role"] == "user"
    assert message["content"] == "First integration message"

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == message["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{message['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == message

    updated = client.patch(
        f"{BASE_URL}{message['id']}",
        json={
            "role": "assistant",
            "content": "Updated integration message",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["conversation_id"] == conversation["id"]
    assert updated.json()["role"] == "assistant"
    assert updated.json()["content"] == "Updated integration message"

    deleted = client.delete(f"{BASE_URL}{message['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{message['id']}").status_code == 404


def test_message_validation_returns_422(client):
    conversation = _create_conversation(client)
    invalid_role = client.post(
        BASE_URL,
        json={
            "conversation_id": conversation["id"],
            "role": "   ",
            "content": "Valid content",
        },
    )
    assert invalid_role.status_code == 422

    invalid_content = client.post(
        BASE_URL,
        json={
            "conversation_id": conversation["id"],
            "role": "user",
            "content": "   ",
        },
    )
    assert invalid_content.status_code == 422


def test_message_patch_blank_role_returns_422(client):
    conversation = _create_conversation(client)
    created = client.post(
        BASE_URL,
        json={
            "conversation_id": conversation["id"],
            "role": "user",
            "content": "Original integration message",
        },
    )
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"role": " "},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_message_missing_conversation_reference_returns_422(client):
    conversation = _create_conversation(client)
    missing_conversation = client.post(
        BASE_URL,
        json={
            "conversation_id": MISSING_ID,
            "role": "user",
            "content": "Message with missing conversation",
        },
    )
    assert missing_conversation.status_code == 422
    assert missing_conversation.json()["detail"] == "Conversation not found"

    message = client.post(
        BASE_URL,
        json={
            "conversation_id": conversation["id"],
            "role": "user",
            "content": "Message with a valid conversation",
        },
    )
    assert message.status_code == 201

    missing_conversation_update = client.patch(
        f"{BASE_URL}{message.json()['id']}",
        json={"conversation_id": MISSING_ID},
    )
    assert missing_conversation_update.status_code == 422
    assert missing_conversation_update.json()["detail"] == "Conversation not found"


def test_missing_message_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"content": "Missing message"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404
