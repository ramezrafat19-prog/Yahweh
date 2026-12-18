from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.order import Order


def get_all_orders(db: Session):
    return db.scalars(
        select(Order)
        .options(
            selectinload(Order.items),
            selectinload(Order.user),
        )
        .order_by(Order.id)
    ).all()


def get_order_for_admin(db: Session, order_id: int):
    return db.scalar(
        select(Order)
        .options(
            selectinload(Order.items),
            selectinload(Order.user),
        )
        .where(Order.id == order_id)
    )
