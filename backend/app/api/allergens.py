from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_admin_user
from app.schemas.allergen import (
    AllergenCreate,
    AllergenUpdate,
    AllergenResponse,
)
from app.services.allergen_service import (
    create_allergen,
    get_allergen,
    get_allergens,
    update_allergen,
    delete_allergen,
)


router = APIRouter(
    prefix="/allergens",
    tags=["Allergens"]
)


@router.post(
    "/",
    response_model=AllergenResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin_user)],
)
def create_allergen_endpoint(
    allergen_data: AllergenCreate,
    db: Session = Depends(get_db)
):
    try:
        return create_allergen(db, allergen_data)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Allergen name already exists"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


@router.get(
    "/",
    response_model=list[AllergenResponse]
)
def get_allergens_endpoint(
    db: Session = Depends(get_db)
):
    try:
        return get_allergens(db)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


@router.get(
    "/{allergen_id}",
    response_model=AllergenResponse
)
def get_allergen_endpoint(
    allergen_id: int,
    db: Session = Depends(get_db)
):
    try:
        allergen = get_allergen(db, allergen_id)

        if not allergen:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Allergen not found"
            )

        return allergen

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


@router.patch(
    "/{allergen_id}",
    response_model=AllergenResponse,
    dependencies=[Depends(get_current_admin_user)],
)
def update_allergen_endpoint(
    allergen_id: int,
    allergen_data: AllergenUpdate,
    db: Session = Depends(get_db)
):
    try:
        allergen = update_allergen(
            db,
            allergen_id,
            allergen_data
        )

        if not allergen:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Allergen not found"
            )

        return allergen

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Allergen name already exists"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


@router.delete(
    "/{allergen_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin_user)],
)
def delete_allergen_endpoint(
    allergen_id: int,
    db: Session = Depends(get_db)
):
    try:
        deleted = delete_allergen(db, allergen_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Allergen not found"
            )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
