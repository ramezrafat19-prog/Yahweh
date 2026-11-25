from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.address import Address
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.payment import Payment
from app.models.user import User
from app.schemas.order import OrderCreate, OrderUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    RecordHasDependenciesError,
    RelatedRecordNotFoundError,
)


def _validate_references(db: Session, user_id: int, address_id: int | None):
    if db.get(User, user_id) is None:
        raise RelatedRecordNotFoundError("User not found")
    if address_id is not None:
        address = db.get(Address, address_id)
        if address is None:
            raise RelatedRecordNotFoundError("Address not found")
        if address.user_id != user_id:
            raise RelatedRecordNotFoundError(
                "Address does not belong to the specified user"
            )


def create_order(db: Session, order_data: OrderCreate):
    _validate_references(db, order_data.user_id, order_data.address_id)
    order = Order(**order_data.model_dump())
    db.add(order)
    return commit_and_refresh(db, order)


def get_order(db: Session, order_id: int):
    return db.get(Order, order_id)


def get_orders(db: Session):
    return db.scalars(select(Order).order_by(Order.id)).all()


def update_order(db: Session, order_id: int, order_data: OrderUpdate):
    order = db.get(Order, order_id)
    if order is None:
        return None

    update_data = order_data.model_dump(exclude_unset=True)
    user_id = update_data.get("user_id", order.user_id)
    address_id = update_data.get("address_id", order.address_id)
    _validate_references(db, user_id, address_id)

    for key, value in update_data.items():
        setattr(order, key, value)
    return commit_and_refresh(db, order)


def delete_order(db: Session, order_id: int):
    order = db.get(Order, order_id)
    if order is None:
        return False

    has_items = db.scalar(
        select(OrderItem.id).where(OrderItem.order_id == order_id).limit(1)
    )
    has_payments = db.scalar(
        select(Payment.id).where(Payment.order_id == order_id).limit(1)
    )
    if has_items or has_payments:
        raise RecordHasDependenciesError(
            "Order has item or payment history and cannot be deleted"
        )

    db.delete(order)
    commit(db)
    return True
