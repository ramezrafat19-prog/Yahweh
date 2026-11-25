from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import raise_database_error, raise_service_error
from app.core.database import get_db
from app.schemas.order_item import OrderItemCreate, OrderItemResponse, OrderItemUpdate
from app.services.exceptions import RelatedRecordNotFoundError
from app.services.order_item_service import (
    create_order_item,
    delete_order_item,
    get_order_item,
    get_order_items,
    update_order_item,
)


router = APIRouter(prefix="/order-items", tags=["Order Items"])


@router.post("/", response_model=OrderItemResponse, status_code=status.HTTP_201_CREATED)
def create_order_item_endpoint(
    item_data: OrderItemCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_order_item(db, item_data)
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[OrderItemResponse])
def get_order_items_endpoint(db: Session = Depends(get_db)):
    try:
        return get_order_items(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{order_item_id}", response_model=OrderItemResponse)
def get_order_item_endpoint(order_item_id: int, db: Session = Depends(get_db)):
    try:
        item = get_order_item(db, order_item_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Order item not found")
        return item
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{order_item_id}", response_model=OrderItemResponse)
def update_order_item_endpoint(
    order_item_id: int,
    item_data: OrderItemUpdate,
    db: Session = Depends(get_db),
):
    try:
        item = update_order_item(db, order_item_id, item_data)
        if item is None:
            raise HTTPException(status_code=404, detail="Order item not found")
        return item
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete("/{order_item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order_item_endpoint(order_item_id: int, db: Session = Depends(get_db)):
    try:
        if not delete_order_item(db, order_item_id):
            raise HTTPException(status_code=404, detail="Order item not found")
    except SQLAlchemyError:
        raise_database_error(db)
