from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.payment import Payment
from app.schemas.payment import PaymentCreate, PaymentUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    OwnershipViolationError,
    RelatedRecordNotFoundError,
)


def _validate_order(db: Session, order_id: int, owner_id: int) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise RelatedRecordNotFoundError("Order not found")
    if order.user_id != owner_id:
        raise OwnershipViolationError
    return order


def create_payment(db: Session, payment_data: PaymentCreate, owner_id: int):
    order = _validate_order(db, payment_data.order_id, owner_id)

    payment = Payment(
        order_id=payment_data.order_id,
        amount=order.total,
        method=payment_data.method,
        status="pending",
        transaction_id=None,
        paid_at=None,
    )
    db.add(payment)
    return commit_and_refresh(db, payment)


def get_payment(db: Session, payment_id: int, owner_id: int):
    return db.scalar(
        select(Payment)
        .join(Order)
        .where(
            Payment.id == payment_id,
            Order.user_id == owner_id,
        )
    )


def get_payments(db: Session, owner_id: int):
    return db.scalars(
        select(Payment)
        .join(Order)
        .where(Order.user_id == owner_id)
        .order_by(Payment.id)
    ).all()


def update_payment(
    db: Session,
    payment_id: int,
    owner_id: int,
    payment_data: PaymentUpdate,
):
    payment = get_payment(db, payment_id, owner_id)
    if payment is None:
        return None

    update_data = payment_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(payment, key, value)
    return commit_and_refresh(db, payment)


def delete_payment(db: Session, payment_id: int, owner_id: int):
    payment = get_payment(db, payment_id, owner_id)
    if payment is None:
        return False

    db.delete(payment)
    commit(db)
    return True
