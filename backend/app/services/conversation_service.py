from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.user import User
from app.schemas.conversation import ConversationCreate, ConversationUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import RelatedRecordNotFoundError


def create_conversation(db: Session, conversation_data: ConversationCreate):
    if db.get(User, conversation_data.user_id) is None:
        raise RelatedRecordNotFoundError("User not found")

    conversation = Conversation(**conversation_data.model_dump())
    db.add(conversation)
    return commit_and_refresh(db, conversation)


def get_conversation(db: Session, conversation_id: int):
    return db.get(Conversation, conversation_id)


def get_conversations(db: Session):
    return db.scalars(
        select(Conversation).order_by(Conversation.id)
    ).all()


def update_conversation(
    db: Session,
    conversation_id: int,
    conversation_data: ConversationUpdate,
):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        return None

    update_data = conversation_data.model_dump(exclude_unset=True)
    if "user_id" in update_data and db.get(User, update_data["user_id"]) is None:
        raise RelatedRecordNotFoundError("User not found")
    for key, value in update_data.items():
        setattr(conversation, key, value)
    return commit_and_refresh(db, conversation)


def delete_conversation(db: Session, conversation_id: int):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        return False

    db.delete(conversation)
    commit(db)
    return True
