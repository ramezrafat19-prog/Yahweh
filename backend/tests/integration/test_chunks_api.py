from uuid import uuid4


BASE_URL = "/api/v1/chunks/"
MISSING_ID = 2_147_483_647


def _create_document(client):
    marker = uuid4().hex
    response = client.post(
        "/api/v1/documents/",
        json={
            "title": f"Chunk Test Document {marker}",
            "source": f"chunk-test-{marker}.txt",
            "source_type": "text",
            "content": f"Document content for chunk test {marker}",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_chunk_create_list_get_patch_delete_with_document(client):
    document = _create_document(client)
    created = client.post(
        BASE_URL,
        json={
            "document_id": document["id"],
            "chunk_index": 0,
            "content": "First integration chunk",
            "token_count": 3,
            "extra_data": {"section": "intro", "labels": ["test"]},
        },
    )

    assert created.status_code == 201
    chunk = created.json()
    assert set(chunk) == {
        "id",
        "document_id",
        "chunk_index",
        "content",
        "token_count",
        "extra_data",
        "created_at",
    }
    assert chunk["document_id"] == document["id"]
    assert chunk["chunk_index"] == 0
    assert chunk["content"] == "First integration chunk"
    assert chunk["token_count"] == 3
    assert chunk["extra_data"] == {"section": "intro", "labels": ["test"]}

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == chunk["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{chunk['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == chunk

    updated = client.patch(
        f"{BASE_URL}{chunk['id']}",
        json={
            "chunk_index": 1,
            "content": "Updated integration chunk",
            "token_count": 4,
            "extra_data": {"section": "body"},
        },
    )
    assert updated.status_code == 200
    assert updated.json()["document_id"] == document["id"]
    assert updated.json()["chunk_index"] == 1
    assert updated.json()["content"] == "Updated integration chunk"
    assert updated.json()["token_count"] == 4
    assert updated.json()["extra_data"] == {"section": "body"}

    deleted = client.delete(f"{BASE_URL}{chunk['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{chunk['id']}").status_code == 404


def test_chunk_validation_returns_422(client):
    invalid = client.post(
        BASE_URL,
        json={
            "document_id": 1,
            "chunk_index": -1,
            "content": "",
            "token_count": -1,
        },
    )
    assert invalid.status_code == 422


def test_chunk_patch_negative_token_count_returns_422(client):
    document = _create_document(client)
    created = client.post(
        BASE_URL,
        json={
            "document_id": document["id"],
            "chunk_index": 0,
            "content": "Original integration chunk",
            "token_count": 3,
            "extra_data": {"section": "intro"},
        },
    )
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"token_count": -1},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_chunk_missing_document_reference_returns_422(client):
    document = _create_document(client)
    payload = {
        "document_id": MISSING_ID,
        "chunk_index": 0,
        "content": "Chunk with missing document",
    }

    missing_document = client.post(BASE_URL, json=payload)
    assert missing_document.status_code == 422
    assert missing_document.json()["detail"] == "Document not found"

    created = client.post(
        BASE_URL,
        json={**payload, "document_id": document["id"]},
    )
    assert created.status_code == 201

    missing_document_update = client.patch(
        f"{BASE_URL}{created.json()['id']}",
        json={"document_id": MISSING_ID},
    )
    assert missing_document_update.status_code == 422
    assert missing_document_update.json()["detail"] == "Document not found"


def test_chunk_index_is_unique_per_document(client):
    first_document = _create_document(client)
    second_document = _create_document(client)

    first_chunk = client.post(
        BASE_URL,
        json={
            "document_id": first_document["id"],
            "chunk_index": 0,
            "content": "First document chunk",
        },
    )
    second_document_chunk = client.post(
        BASE_URL,
        json={
            "document_id": second_document["id"],
            "chunk_index": 0,
            "content": "Second document chunk",
        },
    )
    second_chunk = client.post(
        BASE_URL,
        json={
            "document_id": first_document["id"],
            "chunk_index": 1,
            "content": "Second chunk in first document",
        },
    )
    assert first_chunk.status_code == 201
    assert second_document_chunk.status_code == 201
    assert second_chunk.status_code == 201

    duplicate_create = client.post(
        BASE_URL,
        json={
            "document_id": first_document["id"],
            "chunk_index": 0,
            "content": "Duplicate index for first document",
        },
    )
    assert duplicate_create.status_code == 409

    duplicate_update = client.patch(
        f"{BASE_URL}{second_chunk.json()['id']}",
        json={"chunk_index": 0},
    )
    assert duplicate_update.status_code == 409


def test_missing_chunk_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"content": "Missing chunk"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404
