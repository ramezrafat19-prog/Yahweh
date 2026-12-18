from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.address import Address
from app.models.conversation import Conversation
from app.models.order import Order
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    DuplicateRecordError,
    RecordHasDependenciesError,
)


def create_user(db: Session, user_data: UserCreate):
    existing_user = db.scalar(
        select(User).where(User.email == user_data.email)
    )
    if existing_user:
        raise DuplicateRecordError("User email already exists")

    user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        phone=user_data.phone,
        password_hash=hash_password(user_data.password.get_secret_value()),
    )
    db.add(user)
    return commit_and_refresh(db, user)


def get_user(db: Session, user_id: int, owner_id: int):
    return db.scalar(
        select(User).where(User.id == user_id, User.id == owner_id)
    )


def get_users(db: Session, owner_id: int):
    return db.scalars(
        select(User).where(User.id == owner_id).order_by(User.id)
    ).all()


def update_user(
    db: Session,
    user_id: int,
    owner_id: int,
    user_data: UserUpdate,
):
    user = get_user(db, user_id, owner_id)
    if user is None:
        return None

    update_data = user_data.model_dump(exclude_unset=True)
    if "email" in update_data:
        existing_user = db.scalar(
            select(User).where(
                User.email == update_data["email"],
                User.id != user_id
            )
        )
        if existing_user:
            raise DuplicateRecordError("User email already exists")

    for key, value in update_data.items():
        setattr(user, key, value)
    return commit_and_refresh(db, user)


def delete_user(db: Session, user_id: int, owner_id: int):
    user = get_user(db, user_id, owner_id)
    if user is None:
        return False

    has_addresses = db.scalar(
        select(Address.id).where(Address.user_id == user_id).limit(1)
    )
    has_orders = db.scalar(
        select(Order.id).where(Order.user_id == user_id).limit(1)
    )
    has_reservations = db.scalar(
        select(Reservation.id).where(Reservation.user_id == user_id).limit(1)
    )
    has_conversations = db.scalar(
        select(Conversation.id).where(Conversation.user_id == user_id).limit(1)
    )
    if any((has_addresses, has_orders, has_reservations, has_conversations)):
        raise RecordHasDependenciesError(
            "User has related records and cannot be deleted"
        )

    db.delete(user)
    commit(db)
    return True
