from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.schemas.document import DocumentCreate, DocumentUpdate
from app.services.database import commit, commit_and_refresh


def create_document(db: Session, document_data: DocumentCreate):
    document = Document(**document_data.model_dump())
    db.add(document)
    return commit_and_refresh(db, document)


def get_document(db: Session, document_id: int):
    return db.get(Document, document_id)


def get_documents(db: Session):
    return db.scalars(select(Document).order_by(Document.id)).all()


def update_document(db: Session, document_id: int, document_data: DocumentUpdate):
    document = db.get(Document, document_id)
    if document is None:
        return None

    for key, value in document_data.model_dump(exclude_unset=True).items():
        setattr(document, key, value)
    return commit_and_refresh(db, document)


def delete_document(db: Session, document_id: int):
    document = db.get(Document, document_id)
    if document is None:
        return False

    db.delete(document)
    commit(db)
    return True
