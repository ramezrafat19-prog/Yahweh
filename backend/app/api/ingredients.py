from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_admin_user
from app.schemas.ingredient import (
    IngredientCreate,
    IngredientUpdate,
    IngredientResponse,
)
from app.services.ingredient_service import (
    create_ingredient,
    get_ingredient,
    get_ingredients,
    update_ingredient,
    delete_ingredient,
)


router = APIRouter(
    prefix="/ingredients",
    tags=["Ingredients"]
)


@router.post(
    "/",
    response_model=IngredientResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin_user)],
)
def create_ingredient_endpoint(
    ingredient_data: IngredientCreate,
    db: Session = Depends(get_db)
):
    try:
        return create_ingredient(db, ingredient_data)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


@router.get(
    "/",
    response_model=list[IngredientResponse]
)
def get_ingredients_endpoint(
    db: Session = Depends(get_db)
):
    return get_ingredients(db)


@router.get(
    "/{ingredient_id}",
    response_model=IngredientResponse
)
def get_ingredient_endpoint(
    ingredient_id: int,
    db: Session = Depends(get_db)
):
    ingredient = get_ingredient(db, ingredient_id)

    if not ingredient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ingredient not found"
        )

    return ingredient


@router.patch(
    "/{ingredient_id}",
    response_model=IngredientResponse,
    dependencies=[Depends(get_current_admin_user)],
)
def update_ingredient_endpoint(
    ingredient_id: int,
    ingredient_data: IngredientUpdate,
    db: Session = Depends(get_db)
):
    try:
        ingredient = update_ingredient(
            db,
            ingredient_id,
            ingredient_data
        )

        if not ingredient:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ingredient not found"
            )

        return ingredient

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


@router.delete(
    "/{ingredient_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin_user)],
)
def delete_ingredient_endpoint(
    ingredient_id: int,
    db: Session = Depends(get_db)
):
    try:
        deleted = delete_ingredient(db, ingredient_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ingredient not found"
            )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )