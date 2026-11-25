from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.models.document import Document
from app.schemas.chunk import ChunkCreate, ChunkUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    DuplicateRecordError,
    RelatedRecordNotFoundError,
)


def _validate_document(db: Session, document_id: int):
    if db.get(Document, document_id) is None:
        raise RelatedRecordNotFoundError("Document not found")


def _validate_chunk_index(
    db: Session,
    document_id: int,
    chunk_index: int,
    chunk_id: int | None = None,
):
    statement = select(Chunk).where(
        Chunk.document_id == document_id,
        Chunk.chunk_index == chunk_index,
    )
    if chunk_id is not None:
        statement = statement.where(Chunk.id != chunk_id)
    if db.scalar(statement):
        raise DuplicateRecordError(
            "Chunk index already exists for this document"
        )


def create_chunk(db: Session, chunk_data: ChunkCreate):
    _validate_document(db, chunk_data.document_id)
    _validate_chunk_index(
        db,
        chunk_data.document_id,
        chunk_data.chunk_index,
    )
    chunk = Chunk(**chunk_data.model_dump())
    db.add(chunk)
    return commit_and_refresh(db, chunk)


def get_chunk(db: Session, chunk_id: int):
    return db.get(Chunk, chunk_id)


def get_chunks(db: Session):
    return db.scalars(select(Chunk).order_by(Chunk.id)).all()


def update_chunk(db: Session, chunk_id: int, chunk_data: ChunkUpdate):
    chunk = db.get(Chunk, chunk_id)
    if chunk is None:
        return None

    update_data = chunk_data.model_dump(exclude_unset=True)
    document_id = update_data.get("document_id", chunk.document_id)
    chunk_index = update_data.get("chunk_index", chunk.chunk_index)
    if "document_id" in update_data:
        _validate_document(db, document_id)
    if "document_id" in update_data or "chunk_index" in update_data:
        _validate_chunk_index(db, document_id, chunk_index, chunk_id)

    for key, value in update_data.items():
        setattr(chunk, key, value)
    return commit_and_refresh(db, chunk)


def delete_chunk(db: Session, chunk_id: int):
    chunk = db.get(Chunk, chunk_id)
    if chunk is None:
        return False

    db.delete(chunk)
    commit(db)
    return True
