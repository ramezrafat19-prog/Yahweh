from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import raise_database_error
from app.core.database import get_db
from app.core.security import get_current_admin_user
from app.schemas.document import DocumentCreate, DocumentResponse, DocumentUpdate
from app.services.document_service import (
    create_document,
    delete_document,
    get_document,
    get_documents,
    update_document,
)


router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin_user)],
)
def create_document_endpoint(document_data: DocumentCreate, db: Session = Depends(get_db)):
    try:
        return create_document(db, document_data)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[DocumentResponse])
def get_documents_endpoint(db: Session = Depends(get_db)):
    try:
        return get_documents(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document_endpoint(document_id: int, db: Session = Depends(get_db)):
    try:
        document = get_document(db, document_id)
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found")
        return document
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
    dependencies=[Depends(get_current_admin_user)],
)
def update_document_endpoint(
    document_id: int,
    document_data: DocumentUpdate,
    db: Session = Depends(get_db),
):
    try:
        document = update_document(db, document_id, document_data)
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found")
        return document
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin_user)],
)
def delete_document_endpoint(document_id: int, db: Session = Depends(get_db)):
    try:
        if not delete_document(db, document_id):
            raise HTTPException(status_code=404, detail="Document not found")
    except SQLAlchemyError:
        raise_database_error(db)
