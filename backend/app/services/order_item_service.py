from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.menu_item import MenuItem
from app.models.order import Order
from app.models.order_item import OrderItem
from app.schemas.order_item import OrderItemCreate, OrderItemUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    OwnershipViolationError,
    RelatedRecordNotFoundError,
)


def _validate_references(
    db: Session,
    order_id: int,
    menu_item_id: int,
    owner_id: int,
) -> tuple[Order, MenuItem]:
    order = db.get(Order, order_id)
    if order is None:
        raise RelatedRecordNotFoundError("Order not found")
    if order.user_id != owner_id:
        raise OwnershipViolationError

    menu_item = db.get(MenuItem, menu_item_id)
    if menu_item is None:
        raise RelatedRecordNotFoundError("Menu item not found")
    return order, menu_item


def _recalculate_order_totals(db: Session, order: Order):
    subtotal = db.scalar(
        select(func.sum(OrderItem.quantity * OrderItem.unit_price)).where(
            OrderItem.order_id == order.id
        )
    )
    order.subtotal = subtotal if subtotal is not None else Decimal("0.00")
    order.total = order.subtotal + order.delivery_fee


def create_order_item(
    db: Session,
    item_data: OrderItemCreate,
    owner_id: int,
):
    order, menu_item = _validate_references(
        db,
        item_data.order_id,
        item_data.menu_item_id,
        owner_id,
    )
    item = OrderItem(
        order_id=item_data.order_id,
        menu_item_id=item_data.menu_item_id,
        quantity=item_data.quantity,
        unit_price=menu_item.price,
    )
    db.add(item)
    db.flush()
    _recalculate_order_totals(db, order)
    return commit_and_refresh(db, item)


def get_order_item(db: Session, order_item_id: int, owner_id: int):
    return db.scalar(
        select(OrderItem)
        .join(Order)
        .where(
            OrderItem.id == order_item_id,
            Order.user_id == owner_id,
        )
    )


def get_order_items(db: Session, owner_id: int):
    return db.scalars(
        select(OrderItem)
        .join(Order)
        .where(Order.user_id == owner_id)
        .order_by(OrderItem.id)
    ).all()


def update_order_item(
    db: Session,
    order_item_id: int,
    owner_id: int,
    item_data: OrderItemUpdate,
):
    item = get_order_item(db, order_item_id, owner_id)
    if item is None:
        return None

    update_data = item_data.model_dump(exclude_unset=True)
    previous_order = db.get(Order, item.order_id)
    if previous_order is None:
        raise RelatedRecordNotFoundError("Order not found")

    order_id = update_data.get("order_id", item.order_id)
    menu_item_id = update_data.get("menu_item_id", item.menu_item_id)
    order, menu_item = _validate_references(
        db,
        order_id,
        menu_item_id,
        owner_id,
    )

    for key, value in update_data.items():
        setattr(item, key, value)
    item.unit_price = menu_item.price

    db.flush()
    _recalculate_order_totals(db, previous_order)
    if order.id != previous_order.id:
        _recalculate_order_totals(db, order)
    return commit_and_refresh(db, item)


def delete_order_item(db: Session, order_item_id: int, owner_id: int):
    item = get_order_item(db, order_item_id, owner_id)
    if item is None:
        return False

    order = db.get(Order, item.order_id)
    if order is None:
        raise RelatedRecordNotFoundError("Order not found")

    db.delete(item)
    db.flush()
    _recalculate_order_totals(db, order)
    commit(db)
    return True
