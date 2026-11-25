from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import raise_database_error, raise_service_error
from app.core.database import get_db
from app.schemas.message import MessageCreate, MessageResponse, MessageUpdate
from app.services.exceptions import RelatedRecordNotFoundError
from app.services.message_service import (
    create_message,
    delete_message,
    get_message,
    get_messages,
    update_message,
)


router = APIRouter(prefix="/messages", tags=["Messages"])


@router.post("/", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def create_message_endpoint(message_data: MessageCreate, db: Session = Depends(get_db)):
    try:
        return create_message(db, message_data)
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[MessageResponse])
def get_messages_endpoint(db: Session = Depends(get_db)):
    try:
        return get_messages(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{message_id}", response_model=MessageResponse)
def get_message_endpoint(message_id: int, db: Session = Depends(get_db)):
    try:
        message = get_message(db, message_id)
        if message is None:
            raise HTTPException(status_code=404, detail="Message not found")
        return message
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{message_id}", response_model=MessageResponse)
def update_message_endpoint(
    message_id: int,
    message_data: MessageUpdate,
    db: Session = Depends(get_db),
):
    try:
        message = update_message(db, message_id, message_data)
        if message is None:
            raise HTTPException(status_code=404, detail="Message not found")
        return message
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete("/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_message_endpoint(message_id: int, db: Session = Depends(get_db)):
    try:
        if not delete_message(db, message_id):
            raise HTTPException(status_code=404, detail="Message not found")
    except SQLAlchemyError:
        raise_database_error(db)
