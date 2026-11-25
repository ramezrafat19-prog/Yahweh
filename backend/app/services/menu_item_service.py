
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.menu_item import MenuItem
from app.models.category import Category
from app.models.ingredient import Ingredient
from app.models.allergen import Allergen

from app.schemas.menu_item import MenuItemCreate, MenuItemUpdate


def create_menu_item(db: Session, data: MenuItemCreate):
    if not db.get(Category, data.category_id):
        raise ValueError("Category not found")

    ingredients = db.scalars(
        select(Ingredient).where(
            Ingredient.id.in_(data.ingredient_ids)
        )
    ).all()

    allergens = db.scalars(
        select(Allergen).where(
            Allergen.id.in_(data.allergen_ids)
        )
    ).all()

    if len(ingredients) != len(set(data.ingredient_ids)):
        raise ValueError("One or more ingredients not found")

    if len(allergens) != len(set(data.allergen_ids)):
        raise ValueError("One or more allergens not found")

    menu_item = MenuItem(
        category_id=data.category_id,
        name=data.name,
        description=data.description,
        price=data.price,
        image_url=str(data.image_url) if data.image_url else None,
        is_available=data.is_available,
        preparation_time=data.preparation_time,
        ingredients=ingredients,
        allergens=allergens
    )

    db.add(menu_item)
    db.commit()
    db.refresh(menu_item)
    return menu_item


def get_menu_item(db: Session, menu_item_id: int):
    statement = (
        select(MenuItem)
        .options(
            selectinload(MenuItem.ingredients),
            selectinload(MenuItem.allergens)
        )
        .where(MenuItem.id == menu_item_id)
    )
    return db.scalar(statement)


def get_menu_items(db: Session):
    statement = (
        select(MenuItem)
        .options(
            selectinload(MenuItem.ingredients),
            selectinload(MenuItem.allergens)
        )
        .order_by(MenuItem.id)
    )
    return db.scalars(statement).all()


def update_menu_item(
    db: Session,
    menu_item_id: int,
    data: MenuItemUpdate
):
    menu_item = db.get(MenuItem, menu_item_id)

    if not menu_item:
        return None

    update_data = data.model_dump(exclude_unset=True)

    if "category_id" in update_data:
        if not db.get(Category, update_data["category_id"]):
            raise ValueError("Category not found")

    if "ingredient_ids" in update_data:
        ids = update_data.pop("ingredient_ids") or []
        ingredients = db.scalars(
            select(Ingredient).where(Ingredient.id.in_(ids))
        ).all()

        if len(ingredients) != len(set(ids)):
            raise ValueError("One or more ingredients not found")

        menu_item.ingredients = ingredients

    if "allergen_ids" in update_data:
        ids = update_data.pop("allergen_ids") or []
        allergens = db.scalars(
            select(Allergen).where(Allergen.id.in_(ids))
        ).all()

        if len(allergens) != len(set(ids)):
            raise ValueError("One or more allergens not found")

        menu_item.allergens = allergens

    for key, value in update_data.items():
        if key == "image_url" and value is not None:
            value = str(value)
        setattr(menu_item, key, value)

    db.commit()
    db.refresh(menu_item)
    return menu_item


def delete_menu_item(db: Session, menu_item_id: int):
    menu_item = db.get(MenuItem, menu_item_id)

    if not menu_item:
        return False

    db.delete(menu_item)
    db.commit()
    return True
