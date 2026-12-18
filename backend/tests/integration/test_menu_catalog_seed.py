from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from scripts.seed_menu_catalog import (
    SeedError,
    _run_seed,
    load_frontend_catalog,
    seed_catalog,
)


def test_seed_is_idempotent_and_menu_api_returns_source_values(client, db_session):
    from app.models.category import Category
    from app.models.ingredient import Ingredient
    from app.models.menu_item import MenuItem

    catalog = load_frontend_catalog()
    existing_source_products = {
        record.slug: (record.is_available, record.preparation_time)
        for record in db_session.scalars(
            select(MenuItem).where(
                MenuItem.slug.in_([product.slug for product in catalog.products])
            )
        ).all()
    }
    first = seed_catalog(db_session, catalog)

    assert (
        first.products_created
        + first.products_updated
        + first.products_unchanged
        == len(catalog.products)
    )
    assert (
        first.categories_created + first.categories_unchanged
        == len(catalog.categories)
    )
    ingredient_names = {
        ingredient
        for product in catalog.products
        for ingredient in product.ingredients
    }
    assert (
        first.ingredients_created + first.ingredients_unchanged
        == len(ingredient_names)
    )

    categories = {
        category.name: category.id
        for category in db_session.scalars(select(Category)).all()
    }
    records = db_session.scalars(
        select(MenuItem)
        .where(MenuItem.slug.in_([product.slug for product in catalog.products]))
        .order_by(MenuItem.slug)
    ).all()
    products_by_slug = {record.slug: record for record in records}
    assert len(products_by_slug) == len(catalog.products)

    for product in catalog.products:
        record = products_by_slug[product.slug]
        assert record.name == product.name
        assert record.category_id == categories[product.category]
        assert record.description == product.description
        assert record.price == product.price
        assert record.image_url == product.image_url
        if product.slug in existing_source_products:
            assert (
                record.is_available,
                record.preparation_time,
            ) == existing_source_products[product.slug]
        else:
            assert record.is_available is True
            assert record.preparation_time is None
        assert {ingredient.name for ingredient in record.ingredients} == set(
            product.ingredients
        )

    api_categories = client.get("/api/v1/categories/")
    api_products = client.get("/api/v1/menu-items/")
    assert api_categories.status_code == 200
    assert api_products.status_code == 200
    api_category_ids = {
        category["name"]: category["id"] for category in api_categories.json()
    }
    api_products_list = api_products.json()

    for source_product in catalog.products:
        matching_products = [
            product
            for product in api_products_list
            if product["name"] == source_product.name
            and product["category_id"] == api_category_ids[source_product.category]
        ]
        assert len(matching_products) == 1
        api_product = matching_products[0]
        assert api_product["slug"] == source_product.slug
        assert api_product["category_id"] == api_category_ids[source_product.category]
        assert api_product["description"] == source_product.description
        assert Decimal(api_product["price"]) == source_product.price
        assert api_product["image_url"] == source_product.image_url
        record = products_by_slug[source_product.slug]
        assert api_product["is_available"] is record.is_available
        assert api_product["preparation_time"] == record.preparation_time

    second = seed_catalog(db_session, catalog)
    assert second.products_created == 0
    assert second.products_updated == 0
    assert second.products_unchanged == len(catalog.products)
    assert second.categories_created == 0
    assert second.categories_unchanged == len(catalog.categories)
    assert second.ingredients_created == 0
    assert second.ingredients_unchanged == len(ingredient_names)
    assert db_session.scalar(
        select(func.count()).select_from(MenuItem).where(
            MenuItem.slug.in_([product.slug for product in catalog.products])
        )
    ) == len(catalog.products)
    assert db_session.scalar(
        select(func.count()).select_from(Category).where(
            Category.name.in_(catalog.categories)
        )
    ) == len(catalog.categories)
    assert db_session.scalar(
        select(func.count()).select_from(Ingredient).where(
            Ingredient.name.in_(ingredient_names)
        )
    ) == len(ingredient_names)

    changed_product = replace(
        catalog.products[0],
        price=catalog.products[0].price + Decimal("1.00"),
    )
    changed_catalog = replace(
        catalog,
        products=(changed_product, *catalog.products[1:]),
    )
    source_product_record = products_by_slug[changed_product.slug]
    availability_before_update = source_product_record.is_available
    prep_time_before_update = source_product_record.preparation_time
    update_result = seed_catalog(db_session, changed_catalog)
    assert update_result.products_updated == 1
    assert update_result.products_unchanged == len(catalog.products) - 1
    assert source_product_record.price == changed_product.price
    assert source_product_record.is_available is availability_before_update
    assert source_product_record.preparation_time == prep_time_before_update


def test_seed_transaction_rolls_back_after_controlled_insert_failure(db_session):
    from sqlalchemy import event

    from app.models.category import Category
    from app.models.ingredient import Ingredient
    from app.models.menu_item import MenuItem

    source_catalog = load_frontend_catalog()
    marker = uuid4().hex[:8]
    category_names = {
        name: f"{name} {marker}" for name in source_catalog.categories
    }
    catalog = replace(
        source_catalog,
        categories=tuple(category_names.values()),
        products=tuple(
            replace(
                product,
                slug=f"{product.slug}-{marker}",
                name=f"{product.name} {marker}",
                category=category_names[product.category],
                ingredients=tuple(
                    f"{ingredient} {marker}"
                    for ingredient in product.ingredients
                ),
            )
            for product in source_catalog.products
        ),
    )
    before_counts = (
        db_session.scalar(select(func.count()).select_from(Category)),
        db_session.scalar(select(func.count()).select_from(Ingredient)),
        db_session.scalar(select(func.count()).select_from(MenuItem)),
    )
    inserted = 0

    def fail_on_second_product(mapper, connection, target):
        nonlocal inserted
        inserted += 1
        if inserted == 2:
            raise RuntimeError("controlled seed failure")

    event.listen(MenuItem, "before_insert", fail_on_second_product)
    try:
        with pytest.raises(RuntimeError, match="controlled seed failure"):
            with db_session.begin_nested():
                seed_catalog(db_session, catalog)
    finally:
        event.remove(MenuItem, "before_insert", fail_on_second_product)

    after_counts = (
        db_session.scalar(select(func.count()).select_from(Category)),
        db_session.scalar(select(func.count()).select_from(Ingredient)),
        db_session.scalar(select(func.count()).select_from(MenuItem)),
    )
    assert after_counts == before_counts


def test_seed_refuses_non_test_database_before_connecting(monkeypatch):
    from scripts import seed_menu_catalog

    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://127.0.0.1:5432/yahweh_db",
    )
    monkeypatch.setattr(
        seed_menu_catalog,
        "create_engine",
        lambda *args, **kwargs: pytest.fail("database connection was attempted"),
    )

    with pytest.raises(SeedError, match="must target yahweh_test"):
        _run_seed(load_frontend_catalog())
