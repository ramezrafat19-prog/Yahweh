from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.order import Order
from app.models.payment import Payment
from app.schemas.payment import PaymentCreate, PaymentUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    DuplicateRecordError,
    RelatedRecordNotFoundError,
)


def _validate_order(db: Session, order_id: int):
    if db.get(Order, order_id) is None:
        raise RelatedRecordNotFoundError("Order not found")


def _validate_transaction_id(
    db: Session,
    transaction_id: str | None,
    payment_id: int | None = None,
):
    if transaction_id is None:
        return
    statement = select(Payment).where(Payment.transaction_id == transaction_id)
    if payment_id is not None:
        statement = statement.where(Payment.id != payment_id)
    if db.scalar(statement):
        raise DuplicateRecordError("Payment transaction ID already exists")


def create_payment(db: Session, payment_data: PaymentCreate):
    _validate_order(db, payment_data.order_id)
    transaction_id = (
        payment_data.transaction_id.get_secret_value()
        if payment_data.transaction_id is not None
        else None
    )
    _validate_transaction_id(db, transaction_id)

    payment = Payment(
        order_id=payment_data.order_id,
        amount=payment_data.amount,
        method=payment_data.method,
        status=payment_data.status,
        transaction_id=transaction_id,
        paid_at=payment_data.paid_at,
    )
    db.add(payment)
    return commit_and_refresh(db, payment)


def get_payment(db: Session, payment_id: int):
    return db.get(Payment, payment_id)


def get_payments(db: Session):
    return db.scalars(select(Payment).order_by(Payment.id)).all()


def update_payment(db: Session, payment_id: int, payment_data: PaymentUpdate):
    payment = db.get(Payment, payment_id)
    if payment is None:
        return None

    update_data = payment_data.model_dump(exclude_unset=True)
    if "order_id" in update_data:
        _validate_order(db, update_data["order_id"])
    if "transaction_id" in update_data:
        transaction_value = update_data["transaction_id"]
        transaction_id = (
            transaction_value.get_secret_value()
            if transaction_value is not None
            else None
        )
        _validate_transaction_id(db, transaction_id, payment_id)
        update_data["transaction_id"] = transaction_id

    for key, value in update_data.items():
        setattr(payment, key, value)
    return commit_and_refresh(db, payment)


def delete_payment(db: Session, payment_id: int):
    payment = db.get(Payment, payment_id)
    if payment is None:
        return False

    db.delete(payment)
    commit(db)
    return True
