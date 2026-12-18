from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.message import MessageCreate, MessageUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    OwnershipViolationError,
    RelatedRecordNotFoundError,
)


def create_message(
    db: Session,
    message_data: MessageCreate,
    owner_id: int,
):
    conversation = db.get(Conversation, message_data.conversation_id)
    if conversation is None:
        raise RelatedRecordNotFoundError("Conversation not found")
    if conversation.user_id != owner_id:
        raise OwnershipViolationError

    message = Message(**message_data.model_dump())
    db.add(message)
    return commit_and_refresh(db, message)


def get_message(db: Session, message_id: int, owner_id: int):
    return db.scalar(
        select(Message)
        .join(Conversation)
        .where(
            Message.id == message_id,
            Conversation.user_id == owner_id,
        )
    )


def get_messages(db: Session, owner_id: int):
    return db.scalars(
        select(Message)
        .join(Conversation)
        .where(Conversation.user_id == owner_id)
        .order_by(Message.id)
    ).all()


def update_message(
    db: Session,
    message_id: int,
    owner_id: int,
    message_data: MessageUpdate,
):
    message = get_message(db, message_id, owner_id)
    if message is None:
        return None

    update_data = message_data.model_dump(exclude_unset=True)
    if "conversation_id" in update_data:
        conversation = db.get(Conversation, update_data["conversation_id"])
        if conversation is None:
            raise RelatedRecordNotFoundError("Conversation not found")
        if conversation.user_id != owner_id:
            raise OwnershipViolationError
    for key, value in update_data.items():
        setattr(message, key, value)
    return commit_and_refresh(db, message)


def delete_message(db: Session, message_id: int, owner_id: int):
    message = get_message(db, message_id, owner_id)
    if message is None:
        return False

    db.delete(message)
    commit(db)
    return True
