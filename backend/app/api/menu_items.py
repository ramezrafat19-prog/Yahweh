
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_admin_user
from app.schemas.menu_item import (
    MenuItemCreate,
    MenuItemUpdate,
    MenuItemResponse
)
from app.services.menu_item_service import (
    create_menu_item,
    get_menu_item,
    get_menu_items,
    update_menu_item,
    delete_menu_item
)


router = APIRouter(
    prefix="/menu-items",
    tags=["Menu Items"]
)


@router.post(
    "/",
    response_model=MenuItemResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin_user)],
)
def create_menu_item_endpoint(
    data: MenuItemCreate,
    db: Session = Depends(get_db)
):
    try:
        return create_menu_item(db, data)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error occurred"
        )


@router.get("/", response_model=list[MenuItemResponse])
def get_menu_items_endpoint(db: Session = Depends(get_db)):
    return get_menu_items(db)


@router.get("/{menu_item_id}", response_model=MenuItemResponse)
def get_menu_item_endpoint(
    menu_item_id: int,
    db: Session = Depends(get_db)
):
    item = get_menu_item(db, menu_item_id)

    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")

    return item


@router.patch(
    "/{menu_item_id}",
    response_model=MenuItemResponse,
    dependencies=[Depends(get_current_admin_user)],
)
def update_menu_item_endpoint(
    menu_item_id: int,
    data: MenuItemUpdate,
    db: Session = Depends(get_db)
):
    try:
        item = update_menu_item(db, menu_item_id, data)

        if not item:
            raise HTTPException(
                status_code=404,
                detail="Menu item not found"
            )

        return item

    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error occurred"
        )


@router.delete(
    "/{menu_item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin_user)],
)
def delete_menu_item_endpoint(
    menu_item_id: int,
    db: Session = Depends(get_db)
):
    try:
        deleted = delete_menu_item(db, menu_item_id)

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Menu item not found"
            )
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error occurred"
        )
