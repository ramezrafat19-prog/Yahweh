from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import raise_database_error, raise_service_error
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.order import OrderCreate, OrderResponse, OrderUpdate
from app.services.exceptions import (
    InvalidOrderError,
    RecordHasDependenciesError,
    RelatedRecordNotFoundError,
)
from app.services.order_service import (
    create_order,
    delete_order,
    get_order,
    get_orders,
    update_order,
)


router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order_endpoint(
    order_data: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return create_order(db, order_data, current_user.id)
    except (InvalidOrderError, RelatedRecordNotFoundError) as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[OrderResponse])
def get_orders_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_orders(db, current_user.id)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{order_id}", response_model=OrderResponse)
def get_order_endpoint(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        order = get_order(db, order_id, current_user.id)
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")
        return order
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{order_id}", response_model=OrderResponse)
def update_order_endpoint(
    order_id: int,
    order_data: OrderUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        order = update_order(
            db,
            order_id,
            current_user.id,
            order_data,
        )
        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")
        return order
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order_endpoint(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        if not delete_order(db, order_id, current_user.id):
            raise HTTPException(status_code=404, detail="Order not found")
    except RecordHasDependenciesError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)
