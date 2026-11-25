from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.message import MessageCreate, MessageUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import RelatedRecordNotFoundError


def create_message(db: Session, message_data: MessageCreate):
    if db.get(Conversation, message_data.conversation_id) is None:
        raise RelatedRecordNotFoundError("Conversation not found")

    message = Message(**message_data.model_dump())
    db.add(message)
    return commit_and_refresh(db, message)


def get_message(db: Session, message_id: int):
    return db.get(Message, message_id)


def get_messages(db: Session):
    return db.scalars(select(Message).order_by(Message.id)).all()


def update_message(db: Session, message_id: int, message_data: MessageUpdate):
    message = db.get(Message, message_id)
    if message is None:
        return None

    update_data = message_data.model_dump(exclude_unset=True)
    if (
        "conversation_id" in update_data
        and db.get(Conversation, update_data["conversation_id"]) is None
    ):
        raise RelatedRecordNotFoundError("Conversation not found")
    for key, value in update_data.items():
        setattr(message, key, value)
    return commit_and_refresh(db, message)


def delete_message(db: Session, message_id: int):
    message = db.get(Message, message_id)
    if message is None:
        return False

    db.delete(message)
    commit(db)
    return True
