from uuid import uuid4


BASE_URL = "/api/v1/documents/"
MISSING_ID = 2_147_483_647


def _document_payload():
    marker = uuid4().hex
    return {
        "title": f"Integration Document {marker}",
        "source": f"integration-source-{marker}.txt",
        "source_type": "text",
        "content": f"Integration document content {marker}",
        "processing_status": "pending",
    }


def test_document_create_list_get_patch_delete(client):
    payload = _document_payload()
    created = client.post(BASE_URL, json=payload)

    assert created.status_code == 201
    document = created.json()
    assert set(document) == {
        "id",
        "title",
        "source",
        "source_type",
        "content",
        "processing_status",
        "created_at",
        "updated_at",
    }
    assert document["title"] == payload["title"]
    assert document["source"] == payload["source"]
    assert document["source_type"] == payload["source_type"]
    assert document["content"] == payload["content"]
    assert document["processing_status"] == "pending"

    listed = client.get(BASE_URL)
    assert listed.status_code == 200
    assert any(item["id"] == document["id"] for item in listed.json())

    fetched = client.get(f"{BASE_URL}{document['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == document

    updated = client.patch(
        f"{BASE_URL}{document['id']}",
        json={
            "title": "Updated Integration Document",
            "content": "Updated integration content",
            "source": None,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated Integration Document"
    assert updated.json()["content"] == "Updated integration content"
    assert updated.json()["source"] is None
    assert updated.json()["processing_status"] == "pending"

    deleted = client.delete(f"{BASE_URL}{document['id']}")
    assert deleted.status_code == 204
    assert client.get(f"{BASE_URL}{document['id']}").status_code == 404


def test_document_validation_returns_422(client):
    invalid_title = client.post(
        BASE_URL,
        json={
            **_document_payload(),
            "title": "   ",
        },
    )
    assert invalid_title.status_code == 422

    invalid_content = client.post(
        BASE_URL,
        json={
            **_document_payload(),
            "content": "",
        },
    )
    assert invalid_content.status_code == 422


def test_document_patch_empty_content_returns_422(client):
    created = client.post(BASE_URL, json=_document_payload())
    assert created.status_code == 201
    original = created.json()

    updated = client.patch(
        f"{BASE_URL}{original['id']}",
        json={"content": ""},
    )
    assert updated.status_code == 422

    fetched = client.get(f"{BASE_URL}{original['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == original


def test_missing_document_get_patch_delete_return_404(client):
    assert client.get(f"{BASE_URL}{MISSING_ID}").status_code == 404
    assert client.patch(
        f"{BASE_URL}{MISSING_ID}",
        json={"title": "Missing Document"},
    ).status_code == 404
    assert client.delete(f"{BASE_URL}{MISSING_ID}").status_code == 404


def test_deleting_document_removes_its_chunks(client):
    document = client.post(BASE_URL, json=_document_payload())
    assert document.status_code == 201

    chunk = client.post(
        "/api/v1/chunks/",
        json={
            "document_id": document.json()["id"],
            "chunk_index": 0,
            "content": "Chunk attached through the API",
        },
    )
    assert chunk.status_code == 201

    deleted = client.delete(f"{BASE_URL}{document.json()['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/chunks/{chunk.json()['id']}").status_code == 404
