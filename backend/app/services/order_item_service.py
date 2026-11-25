from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.menu_item import MenuItem
from app.models.order import Order
from app.models.order_item import OrderItem
from app.schemas.order_item import OrderItemCreate, OrderItemUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import RelatedRecordNotFoundError


def _validate_references(db: Session, order_id: int, menu_item_id: int):
    if db.get(Order, order_id) is None:
        raise RelatedRecordNotFoundError("Order not found")
    if db.get(MenuItem, menu_item_id) is None:
        raise RelatedRecordNotFoundError("Menu item not found")


def create_order_item(db: Session, item_data: OrderItemCreate):
    _validate_references(db, item_data.order_id, item_data.menu_item_id)
    item = OrderItem(**item_data.model_dump())
    db.add(item)
    return commit_and_refresh(db, item)


def get_order_item(db: Session, order_item_id: int):
    return db.get(OrderItem, order_item_id)


def get_order_items(db: Session):
    return db.scalars(select(OrderItem).order_by(OrderItem.id)).all()


def update_order_item(
    db: Session,
    order_item_id: int,
    item_data: OrderItemUpdate,
):
    item = db.get(OrderItem, order_item_id)
    if item is None:
        return None

    update_data = item_data.model_dump(exclude_unset=True)
    order_id = update_data.get("order_id", item.order_id)
    menu_item_id = update_data.get("menu_item_id", item.menu_item_id)
    _validate_references(db, order_id, menu_item_id)

    for key, value in update_data.items():
        setattr(item, key, value)
    return commit_and_refresh(db, item)


def delete_order_item(db: Session, order_item_id: int):
    item = db.get(OrderItem, order_item_id)
    if item is None:
        return False

    db.delete(item)
    commit(db)
    return True
