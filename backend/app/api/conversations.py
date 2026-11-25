from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import raise_database_error, raise_service_error
from app.core.database import get_db
from app.schemas.conversation import (
    ConversationCreate,
    ConversationResponse,
    ConversationUpdate,
)
from app.services.conversation_service import (
    create_conversation,
    delete_conversation,
    get_conversation,
    get_conversations,
    update_conversation,
)
from app.services.exceptions import RelatedRecordNotFoundError


router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.post("/", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation_endpoint(
    conversation_data: ConversationCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_conversation(db, conversation_data)
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[ConversationResponse])
def get_conversations_endpoint(db: Session = Depends(get_db)):
    try:
        return get_conversations(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation_endpoint(conversation_id: int, db: Session = Depends(get_db)):
    try:
        conversation = get_conversation(db, conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{conversation_id}", response_model=ConversationResponse)
def update_conversation_endpoint(
    conversation_id: int,
    conversation_data: ConversationUpdate,
    db: Session = Depends(get_db),
):
    try:
        conversation = update_conversation(db, conversation_id, conversation_data)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation_endpoint(
    conversation_id: int,
    db: Session = Depends(get_db),
):
    try:
        if not delete_conversation(db, conversation_id):
            raise HTTPException(status_code=404, detail="Conversation not found")
    except SQLAlchemyError:
        raise_database_error(db)
