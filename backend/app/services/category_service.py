
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate


def create_category(db: Session, category_data: CategoryCreate):
    existing_category = db.scalar(
        select(Category).where(
            Category.name == category_data.name
        )
    )

    if existing_category:
        raise ValueError("Category already exists")

    category = Category(
        **category_data.model_dump()
    )

    db.add(category)
    db.commit()
    db.refresh(category)

    return category


def get_category(db: Session, category_id: int):
    return db.get(Category, category_id)


def get_categories(db: Session):
    statement = select(Category).order_by(Category.id)

    return db.scalars(statement).all()


def update_category(
    db: Session,
    category_id: int,
    category_data: CategoryUpdate
):
    category = db.get(Category, category_id)

    if not category:
        return None

    update_data = category_data.model_dump(
        exclude_unset=True
    )

    if "name" in update_data:
        existing_category = db.scalar(
            select(Category).where(
                Category.name == update_data["name"],
                Category.id != category_id
            )
        )

        if existing_category:
            raise ValueError("Category name already exists")

    for key, value in update_data.items():
        setattr(category, key, value)

    db.commit()
    db.refresh(category)

    return category


def delete_category(db: Session, category_id: int):
    category = db.get(Category, category_id)

    if not category:
        return False

    db.delete(category)
    db.commit()

    return True
