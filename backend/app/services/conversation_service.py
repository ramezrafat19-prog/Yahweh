from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.user import User
from app.schemas.conversation import ConversationCreate, ConversationUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    OwnershipViolationError,
    RelatedRecordNotFoundError,
)


def create_conversation(
    db: Session,
    conversation_data: ConversationCreate,
    owner_id: int,
):
    if db.get(User, conversation_data.user_id) is None:
        raise RelatedRecordNotFoundError("User not found")
    if conversation_data.user_id != owner_id:
        raise OwnershipViolationError

    conversation = Conversation(**conversation_data.model_dump())
    db.add(conversation)
    return commit_and_refresh(db, conversation)


def get_conversation(db: Session, conversation_id: int, owner_id: int):
    return db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == owner_id,
        )
    )


def get_conversations(db: Session, owner_id: int):
    return db.scalars(
        select(Conversation)
        .where(Conversation.user_id == owner_id)
        .order_by(Conversation.id)
    ).all()


def update_conversation(
    db: Session,
    conversation_id: int,
    owner_id: int,
    conversation_data: ConversationUpdate,
):
    conversation = get_conversation(db, conversation_id, owner_id)
    if conversation is None:
        return None

    update_data = conversation_data.model_dump(exclude_unset=True)
    if "user_id" in update_data and db.get(User, update_data["user_id"]) is None:
        raise RelatedRecordNotFoundError("User not found")
    if update_data.get("user_id", owner_id) != owner_id:
        raise OwnershipViolationError
    for key, value in update_data.items():
        setattr(conversation, key, value)
    return commit_and_refresh(db, conversation)


def delete_conversation(db: Session, conversation_id: int, owner_id: int):
    conversation = get_conversation(db, conversation_id, owner_id)
    if conversation is None:
        return False

    db.delete(conversation)
    commit(db)
    return True
