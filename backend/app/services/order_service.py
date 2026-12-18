from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.address import Address
from app.models.menu_item import MenuItem
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.payment import Payment
from app.schemas.order import OrderCreate, OrderItemInput, OrderUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    InvalidOrderError,
    OwnershipViolationError,
    RecordHasDependenciesError,
    RelatedRecordNotFoundError,
)


def _validate_references(
    db: Session,
    address_id: int | None,
    owner_id: int,
):
    if address_id is not None:
        address = db.get(Address, address_id)
        if address is None:
            raise RelatedRecordNotFoundError("Address not found")
        if address.user_id != owner_id:
            raise OwnershipViolationError


def _add_order_items(
    db: Session,
    order: Order,
    requested_items: list[OrderItemInput],
    menu_items_by_id: dict[int, MenuItem],
) -> Decimal:
    subtotal = Decimal("0.00")
    for requested_item in requested_items:
        menu_item = menu_items_by_id[requested_item.menu_item_id]
        order_item = OrderItem(
            order_id=order.id,
            menu_item_id=menu_item.id,
            quantity=requested_item.quantity,
            unit_price=menu_item.price,
        )
        db.add(order_item)
        subtotal += menu_item.price * requested_item.quantity
    return subtotal


def create_order(db: Session, order_data: OrderCreate, owner_id: int):
    try:
        _validate_references(db, order_data.address_id, owner_id)
        requested_item_ids = {
            item.menu_item_id for item in order_data.items
        }
        menu_items = db.scalars(
            select(MenuItem)
            .where(MenuItem.id.in_(requested_item_ids))
            .with_for_update()
        ).all()
        menu_items_by_id = {item.id: item for item in menu_items}

        if requested_item_ids != menu_items_by_id.keys():
            raise RelatedRecordNotFoundError("Menu item not found")
        if any(not item.is_available for item in menu_items):
            raise InvalidOrderError("One or more menu items are unavailable")

        order = Order(
            user_id=owner_id,
            address_id=order_data.address_id,
            status="pending",
            subtotal=Decimal("0.00"),
            delivery_fee=Decimal("0.00"),
            total=Decimal("0.00"),
            notes=order_data.notes,
        )
        db.add(order)
        db.flush()

        order.subtotal = _add_order_items(
            db,
            order,
            order_data.items,
            menu_items_by_id,
        )
        order.total = order.subtotal + order.delivery_fee
        db.commit()
        db.refresh(order)
        return order
    except Exception:
        db.rollback()
        raise


def get_order(db: Session, order_id: int, owner_id: int):
    return db.scalar(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.id == order_id, Order.user_id == owner_id)
    )


def get_orders(db: Session, owner_id: int):
    return db.scalars(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.user_id == owner_id)
        .order_by(Order.id)
    ).all()


def update_order(
    db: Session,
    order_id: int,
    owner_id: int,
    order_data: OrderUpdate,
):
    order = get_order(db, order_id, owner_id)
    if order is None:
        return None

    update_data = order_data.model_dump(exclude_unset=True)
    address_id = update_data.get("address_id", order.address_id)
    _validate_references(db, address_id, owner_id)

    for key, value in update_data.items():
        setattr(order, key, value)
    return commit_and_refresh(db, order)


def delete_order(db: Session, order_id: int, owner_id: int):
    order = get_order(db, order_id, owner_id)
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
