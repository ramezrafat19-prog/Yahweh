"""Interactively bootstrap the first Yahweh administrator.

This maintenance command creates only a new admin account. It never promotes
an existing customer account. Run it explicitly; it is not imported by the
application startup.
"""

import argparse
import getpass
import os
import re
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_full_name(value: str) -> str:
    value = value.strip()
    if not 1 <= len(value) <= 100:
        raise ValueError("Full name must contain between 1 and 100 characters.")
    return value


def validate_email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 255 or not EMAIL_PATTERN.fullmatch(value):
        raise ValueError("A valid email address is required.")
    return value


def validate_phone(value: str) -> str | None:
    value = value.strip()
    if not value:
        return None
    if len(value) > 20:
        raise ValueError("Phone must contain 20 characters or fewer.")
    return value


def validate_password(password: str) -> None:
    if not 12 <= len(password) <= 255:
        raise ValueError("Password must contain between 12 and 255 characters.")
    if not any(character.isupper() for character in password):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not any(character.islower() for character in password):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not any(character.isdigit() for character in password):
        raise ValueError("Password must contain at least one digit.")


def prompt_for_account() -> tuple[str, str, str | None, str]:
    full_name = validate_full_name(input("Full name: "))
    email = validate_email(input("Email: "))
    phone = validate_phone(input("Phone (optional): "))

    password = getpass.getpass("Password: ")
    validate_password(password)
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise ValueError("Passwords do not match.")

    return full_name, email, phone, password


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create the first Yahweh administrator."
    )
    parser.add_argument(
        "--expected-database",
        default="yahweh_test",
        help="Required actual database name (default: yahweh_test).",
    )
    return parser.parse_args()


def prompt_database_url() -> str:
    database_url = getpass.getpass("yahweh_test PostgreSQL SQLAlchemy URL: ")
    if not database_url:
        raise ValueError("Database URL cannot be empty.")
    return database_url


def validate_database_url(database_url: str):
    from sqlalchemy.engine import make_url

    try:
        url = make_url(database_url)
    except Exception as error:
        raise ValueError("Database URL is invalid.") from error

    if url.get_backend_name() != "postgresql":
        raise ValueError("Database URL must use PostgreSQL.")
    if not url.host or not url.username or url.password is None:
        raise ValueError("Database URL must include host, username, and password.")
    if url.database != "yahweh_test":
        raise ValueError("Database URL must target yahweh_test.")


def get_migration_head() -> str:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    heads = ScriptDirectory.from_config(config).get_heads()
    if len(heads) != 1:
        raise RuntimeError("Repository migration scripts do not have exactly one head.")
    return heads[0]


def main() -> int:
    args = parse_args()
    expected_database = args.expected_database
    if expected_database != "yahweh_test":
        print("Bootstrap refused: this bootstrap may only target yahweh_test.")
        return 2

    try:
        database_url = prompt_database_url()
        validate_database_url(database_url)
        os.environ["DATABASE_URL"] = database_url

        # Importing the existing database module applies the project's
        # load_dotenv() configuration. This process-local assignment is not
        # overridden by dotenv.
        from sqlalchemy import text

        from app.core.database import engine

        migration_head = get_migration_head()

        # Use the existing configured engine for a read-only preflight. No
        # Session is created and no write transaction is opened.
        with engine.connect() as connection:
            actual_database = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()
            alembic_rows = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalars().all()

        if actual_database != "yahweh_test":
            print("Bootstrap refused: connected database did not match yahweh_test.")
            return 2
        if alembic_rows != [migration_head]:
            print("Bootstrap refused: database migration revision did not match repository head.")
            return 2

        full_name, email, phone, password = prompt_for_account()

        from app.core.database import SessionLocal
        from app.core.security import hash_password
        from app.models.user import User

        session = SessionLocal()
        try:
            transaction = session.begin()
            try:
                # Fixed PostgreSQL transaction-level namespace/key for first-
                # administrator bootstrap serialization.
                session.execute(
                    text("SELECT pg_advisory_xact_lock(194825, 1)")
                )

                existing_admin = session.scalar(
                    select(User).where(User.role == "admin").limit(1)
                )
                if existing_admin is not None:
                    transaction.rollback()
                    print("Bootstrap refused: an administrator already exists.")
                    return 2

                existing_user = session.scalar(
                    select(User).where(User.email == email).limit(1)
                )
                if existing_user is not None:
                    transaction.rollback()
                    print(
                        "Bootstrap refused: that email already belongs to "
                        "an existing account."
                    )
                    return 2

                session.add(
                    User(
                        full_name=full_name,
                        email=email,
                        phone=phone,
                        password_hash=hash_password(password),
                        role="admin",
                        is_active=True,
                    )
                )
                transaction.commit()
            except SQLAlchemyError:
                if transaction.is_active:
                    transaction.rollback()
                print("Bootstrap failed: database operation could not be completed.")
                return 1
        except SQLAlchemyError:
            print("Bootstrap failed: database operation could not be completed.")
            return 1
        finally:
            session.close()

        print("Administrator account created successfully.")
        return 0
    except (ValueError, RuntimeError) as error:
        print(f"Bootstrap refused: {error}")
        return 2
    except SQLAlchemyError:
        print("Bootstrap failed: database operation could not be completed.")
        return 1
    except (KeyboardInterrupt, EOFError):
        print("Bootstrap cancelled.")
        return 130
    except Exception:
        print("Bootstrap failed unexpectedly.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
