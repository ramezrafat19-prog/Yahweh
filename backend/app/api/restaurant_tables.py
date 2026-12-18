from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import (
    raise_database_error,
    raise_integrity_error,
    raise_service_error,
)
from app.core.database import get_db
from app.core.security import get_current_admin_user
from app.schemas.restaurant_table import (
    RestaurantTableCreate,
    RestaurantTableResponse,
    RestaurantTableUpdate,
)
from app.services.exceptions import (
    DuplicateRecordError,
    RecordHasDependenciesError,
)
from app.services.restaurant_table_service import (
    create_restaurant_table,
    delete_restaurant_table,
    get_restaurant_table,
    get_restaurant_tables,
    update_restaurant_table,
)


router = APIRouter(prefix="/restaurant-tables", tags=["Restaurant Tables"])


@router.post(
    "/",
    response_model=RestaurantTableResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin_user)],
)
def create_restaurant_table_endpoint(
    table_data: RestaurantTableCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_restaurant_table(db, table_data)
    except DuplicateRecordError as error:
        raise_service_error(error)
    except IntegrityError:
        raise_integrity_error(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[RestaurantTableResponse])
def get_restaurant_tables_endpoint(db: Session = Depends(get_db)):
    try:
        return get_restaurant_tables(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{table_id}", response_model=RestaurantTableResponse)
def get_restaurant_table_endpoint(table_id: int, db: Session = Depends(get_db)):
    try:
        table = get_restaurant_table(db, table_id)
        if table is None:
            raise HTTPException(status_code=404, detail="Restaurant table not found")
        return table
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch(
    "/{table_id}",
    response_model=RestaurantTableResponse,
    dependencies=[Depends(get_current_admin_user)],
)
def update_restaurant_table_endpoint(
    table_id: int,
    table_data: RestaurantTableUpdate,
    db: Session = Depends(get_db),
):
    try:
        table = update_restaurant_table(db, table_id, table_data)
        if table is None:
            raise HTTPException(status_code=404, detail="Restaurant table not found")
        return table
    except DuplicateRecordError as error:
        raise_service_error(error)
    except IntegrityError:
        raise_integrity_error(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete(
    "/{table_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin_user)],
)
def delete_restaurant_table_endpoint(table_id: int, db: Session = Depends(get_db)):
    try:
        if not delete_restaurant_table(db, table_id):
            raise HTTPException(status_code=404, detail="Restaurant table not found")
    except RecordHasDependenciesError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)
