
import time
import uuid

from concurrent.futures import ThreadPoolExecutor, as_completed
from sqlalchemy import select, func

from app.core.database import SessionLocal
from app.models.category import Category


WORKERS = 200
RECORDS_PER_WORKER = 100

run_id = uuid.uuid4().hex[:12]
prefix = f"load{run_id}"


def worker(worker_id):
    db = SessionLocal()

    try:
        names = [
            f"{prefix}-w{worker_id}-{i}"
            for i in range(RECORDS_PER_WORKER)
        ]

        # INSERT
        start = time.perf_counter()

        categories = [
            Category(
                name=name,
                description="Temporary concurrent load test",
                is_active=True
            )
            for name in names
        ]

        db.add_all(categories)
        db.commit()

        insert_time = time.perf_counter() - start

        # READ
        start = time.perf_counter()

        records = db.scalars(
            select(Category).where(
                Category.name.in_(names)
            )
        ).all()

        read_time = time.perf_counter() - start

        assert len(records) == RECORDS_PER_WORKER, (
            f"Worker {worker_id}: "
            f"Expected {RECORDS_PER_WORKER}, got {len(records)}"
        )

        return {
            "worker": worker_id,
            "insert_time": insert_time,
            "read_time": read_time,
            "records": len(records)
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


print("\n========== CONCURRENT LOAD TEST ==========")

overall_start = time.perf_counter()
results = []
errors = []

try:
    with ThreadPoolExecutor(max_workers=WORKERS) as executor:

        futures = [
            executor.submit(worker, worker_id)
            for worker_id in range(WORKERS)
        ]

        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as error:
                errors.append(str(error))

    total_time = time.perf_counter() - overall_start

    print(f"\nWorkers completed: {len(results)}/{WORKERS}")
    print(f"Total records processed: {sum(r['records'] for r in results)}")
    print(f"Total execution time: {total_time:.4f} seconds")

    if results:
        print(
            "Average worker INSERT time:",
            f"{sum(r['insert_time'] for r in results) / len(results):.4f} seconds"
        )

        print(
            "Average worker READ time:",
            f"{sum(r['read_time'] for r in results) / len(results):.4f} seconds"
        )

    if errors:
        print("\nERRORS:")
        for error in errors:
            print(error)

        raise RuntimeError("Concurrent load test failed")

    assert len(results) == WORKERS
    assert sum(r["records"] for r in results) == (
        WORKERS * RECORDS_PER_WORKER
    )

    print("\nALL CONCURRENT LOAD TESTS PASSED!")

finally:
    # Clean up committed temporary test records
    cleanup_db = SessionLocal()

    try:
        deleted = (
            cleanup_db.query(Category)
            .filter(Category.name.like(f"{prefix}%"))
            .delete(synchronize_session=False)
        )

        cleanup_db.commit()
        print(f"Cleanup completed: {deleted} temporary records deleted.")

    except Exception:
        cleanup_db.rollback()
        raise

    finally:
        cleanup_db.close()
