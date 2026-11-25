from sqlalchemy import Table, Column, ForeignKey, Integer

from app.core.database import Base


menu_item_ingredients = Table(
    "menu_item_ingredients",
    Base.metadata,

    Column(
        "menu_item_id",
        Integer,
        ForeignKey("menu_items.id"),
        primary_key=True
    ),

    Column(
        "ingredient_id",
        Integer,
        ForeignKey("ingredients.id"),
        primary_key=True
    )
)


menu_item_allergens = Table(
    "menu_item_allergens",
    Base.metadata,

    Column(
        "menu_item_id",
        Integer,
        ForeignKey("menu_items.id"),
        primary_key=True
    ),

    Column(
        "allergen_id",
        Integer,
        ForeignKey("allergens.id"),
        primary_key=True
    )
)
