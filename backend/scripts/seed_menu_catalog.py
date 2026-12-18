"""Seed the backend catalog from frontend/src/data/menuItems.js.

Run from the backend directory with DATABASE_URL explicitly set to yahweh_test:
    python -m scripts.seed_menu_catalog

Node.js is used only to import the frontend's ES module and serialize its
exports. The script never loads .env or falls back to another database URL.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from pydantic import HttpUrl, TypeAdapter, ValidationError
from sqlalchemy import create_engine, or_, select, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from sqlalchemy.orm import Session, selectinload


TEST_DATABASE = "yahweh_test"
UI_ONLY_CATEGORY = "All"
FRONTEND_EXPORT = """
import { categories, menuItems } from './src/data/menuItems.js';
process.stdout.write(JSON.stringify({ categories, menuItems }));
"""
SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PRICE_PATTERN = re.compile(r"\$(\d+)\.(\d{2})")
HTTP_URL_ADAPTER = TypeAdapter(HttpUrl)


class SeedError(ValueError):
    """A safe, user-correctable catalog or target error."""


@dataclass(frozen=True)
class ProductSeed:
    slug: str
    name: str
    description: str
    price: Decimal
    category: str
    image_url: str
    ingredients: tuple[str, ...]


@dataclass(frozen=True)
class CatalogSeed:
    categories: tuple[str, ...]
    products: tuple[ProductSeed, ...]


@dataclass(frozen=True)
class SeedCounts:
    products_created: int
    products_updated: int
    products_unchanged: int
    categories_created: int
    categories_unchanged: int
    ingredients_created: int
    ingredients_unchanged: int


def _validate_text(
    value: Any,
    field: str,
    maximum_length: int,
) -> str:
    if not isinstance(value, str) or not value or value.strip() != value:
        raise SeedError(f"{field} must be a non-empty, trimmed string")
    if len(value) > maximum_length:
        raise SeedError(f"{field} exceeds {maximum_length} characters")
    return value


def validate_catalog_data(source: Any) -> CatalogSeed:
    if not isinstance(source, dict) or set(source) != {"categories", "menuItems"}:
        raise SeedError("Source must export only categories and menuItems")

    raw_categories = source["categories"]
    raw_products = source["menuItems"]
    if not isinstance(raw_categories, list) or not isinstance(raw_products, list):
        raise SeedError("categories and menuItems must both be arrays")
    if not raw_products:
        raise SeedError("The source catalog contains no products")

    categories = tuple(
        _validate_text(name, "category name", 100)
        for name in raw_categories
    )
    if len(categories) != len(set(categories)):
        raise SeedError("The source contains duplicate category names")
    if categories.count(UI_ONLY_CATEGORY) != 1:
        raise SeedError(
            f"The UI-only {UI_ONLY_CATEGORY!r} category must appear once"
        )
    database_categories = tuple(
        name for name in categories if name != UI_ONLY_CATEGORY
    )

    products: list[ProductSeed] = []
    seen_slugs: set[str] = set()
    seen_natural_keys: set[tuple[str, str]] = set()
    source_fields = {
        "id",
        "name",
        "description",
        "price",
        "category",
        "image",
        "ingredients",
    }

    for index, raw_product in enumerate(raw_products):
        label = f"menuItems[{index}]"
        if not isinstance(raw_product, dict) or set(raw_product) != source_fields:
            raise SeedError(
                f"{label} must contain exactly the supported catalog fields"
            )

        slug = _validate_text(raw_product["id"], f"{label}.id", 150)
        if SLUG_PATTERN.fullmatch(slug) is None:
            raise SeedError(f"{label}.id is not a valid stable slug")
        if slug in seen_slugs:
            raise SeedError(f"Duplicate source product id: {slug}")
        seen_slugs.add(slug)

        name = _validate_text(raw_product["name"], f"{label}.name", 150)
        category = _validate_text(
            raw_product["category"],
            f"{label}.category",
            100,
        )
        if category not in database_categories:
            raise SeedError(
                f"{label}.category does not map to a declared database category"
            )

        natural_key = (category.casefold(), name.casefold())
        if natural_key in seen_natural_keys:
            raise SeedError(
                f"Duplicate source product name/category: {name} ({category})"
            )
        seen_natural_keys.add(natural_key)

        description = raw_product["description"]
        if not isinstance(description, str):
            raise SeedError(f"{label}.description must be a string")

        raw_price = raw_product["price"]
        if not isinstance(raw_price, str):
            raise SeedError(f"{label}.price must be a dollar-formatted string")
        price_match = PRICE_PATTERN.fullmatch(raw_price)
        if price_match is None:
            raise SeedError(f"{label}.price must use the format $0.00")
        try:
            price = Decimal(".".join(price_match.groups()))
        except InvalidOperation as error:
            raise SeedError(f"{label}.price is not a valid decimal") from error
        if price <= 0 or price >= Decimal("100000000"):
            raise SeedError(f"{label}.price is outside Numeric(10, 2) limits")

        image_url = _validate_text(raw_product["image"], f"{label}.image", 500)
        try:
            HTTP_URL_ADAPTER.validate_python(image_url)
        except ValidationError as error:
            raise SeedError(f"{label}.image must be a valid HTTP(S) URL") from error

        raw_ingredients = raw_product["ingredients"]
        if not isinstance(raw_ingredients, list):
            raise SeedError(f"{label}.ingredients must be an array")
        ingredients = tuple(
            _validate_text(value, f"{label}.ingredients[]", 100)
            for value in raw_ingredients
        )
        if len(ingredients) != len(set(ingredients)):
            raise SeedError(f"{label} contains duplicate ingredient names")

        products.append(
            ProductSeed(
                slug=slug,
                name=name,
                description=description,
                price=price,
                category=category,
                image_url=image_url,
                ingredients=ingredients,
            )
        )

    return CatalogSeed(
        categories=database_categories,
        products=tuple(products),
    )


def load_frontend_catalog() -> CatalogSeed:
    project_root = Path(__file__).resolve().parents[2]
    frontend_root = project_root / "frontend"
    try:
        result = subprocess.run(
            ["node", "--input-type=module", "-e", FRONTEND_EXPORT],
            cwd=frontend_root,
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise SeedError("Node.js is required to read the frontend catalog") from error
    except subprocess.CalledProcessError as error:
        raise SeedError(
            "Could not import frontend/src/data/menuItems.js"
        ) from error

    try:
        source = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise SeedError("Frontend catalog export was not valid JSON") from error
    return validate_catalog_data(source)


def _require_test_database_url() -> URL:
    configured_url = os.environ.get("DATABASE_URL")
    if not configured_url:
        raise SeedError(
            "DATABASE_URL must be explicitly set to a yahweh_test database"
        )
    try:
        database_url = make_url(configured_url)
    except (ArgumentError, TypeError, ValueError) as error:
        raise SeedError("DATABASE_URL could not be parsed") from error

    if (
        database_url.get_backend_name() != "postgresql"
        or database_url.database != TEST_DATABASE
    ):
        raise SeedError("Refusing to run: DATABASE_URL must target yahweh_test")
    return database_url


def seed_catalog(session: Session, catalog: CatalogSeed) -> SeedCounts:
    """Synchronize source-backed catalog fields without committing.

    The caller owns the transaction. Existing availability, preparation times,
    ingredient descriptions, and unrelated catalog rows are preserved.
    """
    from app.models.category import Category
    from app.models.ingredient import Ingredient
    from app.models.menu_item import MenuItem

    session.connection().exec_driver_sql(
        "LOCK TABLE categories, ingredients, menu_items, "
        "menu_item_ingredients IN SHARE ROW EXCLUSIVE MODE"
    )

    existing_categories = session.scalars(select(Category)).all()
    categories_by_name = {
        category.name: category for category in existing_categories
    }
    categories_by_folded_name = {
        category.name.casefold(): category for category in existing_categories
    }
    categories_created = 0
    categories_unchanged = 0
    for name in catalog.categories:
        category = categories_by_name.get(name)
        if category is None:
            case_variant = categories_by_folded_name.get(name.casefold())
            if case_variant is not None:
                raise SeedError(
                    f"Existing category {case_variant.name!r} conflicts with {name!r}"
                )
            category = Category(name=name)
            session.add(category)
            categories_by_name[name] = category
            categories_by_folded_name[name.casefold()] = category
            categories_created += 1
        else:
            categories_unchanged += 1
    session.flush()

    source_ingredient_names = tuple(
        dict.fromkeys(
            ingredient
            for product in catalog.products
            for ingredient in product.ingredients
        )
    )
    existing_ingredients = session.scalars(select(Ingredient)).all()
    ingredients_by_name = {
        ingredient.name: ingredient for ingredient in existing_ingredients
    }
    ingredients_by_folded_name = {
        ingredient.name.casefold(): ingredient
        for ingredient in existing_ingredients
    }
    ingredients_created = 0
    ingredients_unchanged = 0
    for name in source_ingredient_names:
        ingredient = ingredients_by_name.get(name)
        if ingredient is None:
            case_variant = ingredients_by_folded_name.get(name.casefold())
            if case_variant is not None:
                raise SeedError(
                    f"Existing ingredient {case_variant.name!r} conflicts with {name!r}"
                )
            ingredient = Ingredient(name=name)
            session.add(ingredient)
            ingredients_by_name[name] = ingredient
            ingredients_by_folded_name[name.casefold()] = ingredient
            ingredients_created += 1
        else:
            ingredients_unchanged += 1
    session.flush()

    category_ids = [categories_by_name[name].id for name in catalog.categories]
    source_slugs = [product.slug for product in catalog.products]
    existing_products = session.scalars(
        select(MenuItem)
        .options(selectinload(MenuItem.ingredients))
        .where(
            or_(
                MenuItem.category_id.in_(category_ids),
                MenuItem.slug.in_(source_slugs),
            )
        )
    ).all()
    products_by_slug = {
        product.slug: product
        for product in existing_products
        if product.slug in source_slugs
    }

    products_created = 0
    products_updated = 0
    products_unchanged = 0
    for product_seed in catalog.products:
        category_id = categories_by_name[product_seed.category].id
        same_name_records = [
            item
            for item in existing_products
            if item.category_id == category_id
            and item.name.casefold() == product_seed.name.casefold()
        ]
        existing_product = products_by_slug.get(product_seed.slug)
        if any(item is not existing_product for item in same_name_records):
            raise SeedError(
                f"Existing menu item conflicts with source product "
                f"{product_seed.name!r} in {product_seed.category!r}"
            )

        ingredient_records = [
            ingredients_by_name[name] for name in product_seed.ingredients
        ]
        if existing_product is None:
            existing_product = MenuItem(
                slug=product_seed.slug,
                category_id=category_id,
                name=product_seed.name,
                description=product_seed.description,
                price=product_seed.price,
                image_url=product_seed.image_url,
                ingredients=ingredient_records,
            )
            session.add(existing_product)
            existing_products.append(existing_product)
            products_by_slug[product_seed.slug] = existing_product
            products_created += 1
            continue

        source_fields_changed = (
            existing_product.category_id != category_id
            or existing_product.name != product_seed.name
            or existing_product.description != product_seed.description
            or existing_product.price != product_seed.price
            or existing_product.image_url != product_seed.image_url
            or {
                ingredient.name for ingredient in existing_product.ingredients
            }
            != set(product_seed.ingredients)
        )
        if source_fields_changed:
            existing_product.category_id = category_id
            existing_product.name = product_seed.name
            existing_product.description = product_seed.description
            existing_product.price = product_seed.price
            existing_product.image_url = product_seed.image_url
            existing_product.ingredients = ingredient_records
            products_updated += 1
        else:
            products_unchanged += 1

    session.flush()
    return SeedCounts(
        products_created=products_created,
        products_updated=products_updated,
        products_unchanged=products_unchanged,
        categories_created=categories_created,
        categories_unchanged=categories_unchanged,
        ingredients_created=ingredients_created,
        ingredients_unchanged=ingredients_unchanged,
    )


def _run_seed(catalog: CatalogSeed) -> SeedCounts:
    database_url = _require_test_database_url()
    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            connected_database = connection.scalar(
                text("SELECT current_database()")
            )
            if connected_database != TEST_DATABASE:
                raise SeedError(
                    "Refusing to run: connected database is not yahweh_test"
                )

            has_slug_column = connection.scalar(
                text(
                    "SELECT EXISTS ("
                    "SELECT 1 FROM information_schema.columns "
                    "WHERE table_schema = current_schema() "
                    "AND table_name = 'menu_items' AND column_name = 'slug'"
                    ")"
                )
            )
            if not has_slug_column:
                raise SeedError(
                    "The menu-item slug migration must be applied before seeding"
                )
            connection.commit()

            with Session(bind=connection) as session:
                with session.begin():
                    return seed_catalog(session, catalog)
    finally:
        engine.dispose()


def main() -> int:
    try:
        catalog = load_frontend_catalog()
        counts = _run_seed(catalog)
    except SeedError as error:
        print(f"Seed refused: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print(
            "Database operation failed; the catalog transaction was rolled back",
            file=sys.stderr,
        )
        return 1

    print(f"Verified database: {TEST_DATABASE}")
    print(
        "Products: "
        f"{counts.products_created} created, "
        f"{counts.products_updated} updated, "
        f"{counts.products_unchanged} unchanged"
    )
    print(
        "Categories: "
        f"{counts.categories_created} created, "
        f"{counts.categories_unchanged} unchanged"
    )
    print(
        "Ingredients: "
        f"{counts.ingredients_created} created, "
        f"{counts.ingredients_unchanged} unchanged"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
