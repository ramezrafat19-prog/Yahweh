
import time
import uuid

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models.category import Category


# Test configuration
TOTAL_RECORDS = 1000
BATCH_SIZE = 100

run_id = uuid.uuid4().hex[:10]
prefix = f"stress_{run_id}_"


def report(operation, elapsed):
    print(f"{operation}: {elapsed:.4f} seconds")


connection = engine.connect()
transaction = connection.begin()
db = Session(bind=connection)

try:
    print("\n========== DATABASE STRESS TEST ==========")

    # 1. INSERT TEST
    start = time.perf_counter()

    for batch_start in range(0, TOTAL_RECORDS, BATCH_SIZE):
        batch_end = min(batch_start + BATCH_SIZE, TOTAL_RECORDS)

        categories = [
            Category(
                name=f"{prefix}{i}",
                description="Temporary stress test category",
                is_active=True
            )
            for i in range(batch_start, batch_end)
        ]

        db.add_all(categories)
        db.flush()

    insert_time = time.perf_counter() - start
    report("INSERT 1000 RECORDS", insert_time)

    # 2. READ TEST
    start = time.perf_counter()

    records = db.scalars(
        select(Category).where(
            Category.name.like(f"{prefix}%")
        )
    ).all()

    read_time = time.perf_counter() - start
    report("READ 1000 RECORDS", read_time)

    assert len(records) == TOTAL_RECORDS, (
        f"Expected {TOTAL_RECORDS}, got {len(records)}"
    )
    print("PASS: All records retrieved successfully")

    # 3. UPDATE TEST
    start = time.perf_counter()

    for category in records:
        category.is_active = False

    db.flush()

    update_time = time.perf_counter() - start
    report("UPDATE 1000 RECORDS", update_time)

    assert all(not category.is_active for category in records)
    print("PASS: All records updated successfully")

    # 4. DELETE TEST
    start = time.perf_counter()

    for category in records:
        db.delete(category)

    db.flush()

    delete_time = time.perf_counter() - start
    report("DELETE 1000 RECORDS", delete_time)

    remaining = db.scalar(
        select(func.count()).select_from(Category).where(
            Category.name.like(f"{prefix}%")
        )
    )

    assert remaining == 0
    print("PASS: All test records deleted successfully")

    print("\n========== ALL TESTS PASSED ==========")

finally:
    db.close()
    transaction.rollback()
    connection.close()

    print("Test transaction rolled back.")
