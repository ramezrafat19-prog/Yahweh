from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import raise_database_error
from app.core.database import get_db
from app.core.security import get_current_admin_user
from app.schemas.admin_order import (
    AdminOrderResponse,
    AdminOrderStatusUpdate,
)
from app.services.admin_order_service import (
    get_all_orders,
    get_order_for_admin,
)
from app.services.database import commit_and_refresh


router = APIRouter(
    prefix="/admin/orders",
    tags=["Admin Orders"],
    dependencies=[Depends(get_current_admin_user)],
)

ALLOWED_TRANSITIONS = {
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"preparing", "cancelled"},
    "preparing": {"ready", "cancelled"},
    "ready": {"completed"},
    "completed": set(),
    "cancelled": set(),
}


@router.get("/", response_model=list[AdminOrderResponse])
def list_admin_orders(db: Session = Depends(get_db)):
    try:
        orders = get_all_orders(db)
        for order in orders:
            order.customer = order.user
        return orders
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{order_id}/status", response_model=AdminOrderResponse)
def update_admin_order_status(
    order_id: int,
    update: AdminOrderStatusUpdate,
    db: Session = Depends(get_db),
):
    try:
        order = get_order_for_admin(db, order_id)
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")

        if update.status not in ALLOWED_TRANSITIONS.get(order.status, set()):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Invalid order status transition",
            )

        order.status = update.status
        order = commit_and_refresh(db, order)
        order.customer = order.user
        return order
    except SQLAlchemyError:
        raise_database_error(db)
