
from uuid import uuid4

from app.core.database import SessionLocal
from app.models import Document, Chunk


with SessionLocal() as db:
    # 1. Create a test document
    document = Document(
        title=f"Test Restaurant Policies {uuid4().hex[:8]}",
        source="test_document.txt",
        source_type="text",
        content=(
            "The restaurant is open daily from 10 AM to 11 PM. "
            "Customers can reserve tables in advance."
        )
    )

    # 2. Add chunks in reverse order to test ordering
    document.chunks = [
        Chunk(
            chunk_index=1,
            content="Customers can reserve tables in advance.",
            token_count=8
        ),
        Chunk(
            chunk_index=0,
            content="The restaurant is open daily from 10 AM to 11 PM.",
            token_count=12
        )
    ]

    db.add(document)
    db.commit()

    print("Document and chunks inserted successfully!")

    # 3. Retrieve the document and its chunks
    saved_document = db.get(Document, document.id)

    print("\nDocument:", saved_document.title)
    print("Document ID:", saved_document.id)

    print("\nChunks:")
    for chunk in saved_document.chunks:
        print(
            f"Index: {chunk.chunk_index} | "
            f"Content: {chunk.content}"
        )

    # 4. Test cascade delete
    db.delete(saved_document)
    db.commit()

    remaining_chunks = (
        db.query(Chunk)
        .filter(Chunk.document_id == document.id)
        .count()
    )

    print("\nRemaining chunks after deleting document:", remaining_chunks)
