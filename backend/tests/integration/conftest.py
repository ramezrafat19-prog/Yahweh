import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


TEST_DATABASE = "yahweh_test"
TEST_HOST = "127.0.0.1"
TEST_PORT = 5432
TEST_USER = "postgres"
EXPECTED_REVISION = "b7e5d91c4a26"


def _is_expected_test_database(url) -> bool:
    return (
        url.get_backend_name() == "postgresql"
        and url.host == TEST_HOST
        and url.port == TEST_PORT
        and url.username == TEST_USER
        and url.database == TEST_DATABASE
    )


@pytest.fixture(scope="session")
def verified_test_engine() -> Iterator[Engine]:
    backend_root = Path(__file__).resolve().parents[2]
    original_database_url = os.environ.get("DATABASE_URL")
    load_dotenv(dotenv_path=backend_root / ".env")

    configured_url = os.environ.get("DATABASE_URL")
    if not configured_url:
        pytest.exit(
            "DATABASE_URL is not configured; no HTTP requests were made",
            returncode=2,
        )

    try:
        base_url = make_url(configured_url)
    except (TypeError, ValueError):
        pytest.exit(
            "DATABASE_URL could not be parsed; credentials are omitted",
            returncode=2,
        )

    test_url = base_url.set(
        host=TEST_HOST,
        port=TEST_PORT,
        username=TEST_USER,
        database=TEST_DATABASE,
    )
    if (
        test_url.get_backend_name() != "postgresql"
        or test_url.host != TEST_HOST
        or (test_url.port or TEST_PORT) != TEST_PORT
        or test_url.username != TEST_USER
        or test_url.database != TEST_DATABASE
    ):
        pytest.exit(
            "Test database URL safety check failed; no HTTP requests were made",
            returncode=2,
        )

    engine = create_engine(test_url)
    preflight_error = None
    try:
        with engine.connect() as connection:
            try:
                connection.exec_driver_sql("SET TRANSACTION READ ONLY")
                connected_database = connection.execute(
                    text("SELECT current_database()")
                ).scalar_one()
                if connected_database != TEST_DATABASE:
                    preflight_error = (
                        "Connected database was not yahweh_test; "
                        "no HTTP requests were made"
                    )
                else:
                    revisions = connection.execute(
                        text(
                            "SELECT version_num "
                            "FROM alembic_version ORDER BY version_num"
                        )
                    ).scalars().all()
                    if revisions != [EXPECTED_REVISION]:
                        preflight_error = (
                            "Test database Alembic revision did not match "
                            "b7e5d91c4a26; no HTTP requests were made"
                        )
            finally:
                connection.rollback()
    except SQLAlchemyError as error:
        engine.dispose()
        pytest.exit(
            "Test database preflight failed "
            f"({type(error).__name__}); credentials are omitted and "
            "no HTTP requests were made",
            returncode=2,
        )

    if preflight_error:
        engine.dispose()
        pytest.exit(preflight_error, returncode=2)

    os.environ["DATABASE_URL"] = test_url.render_as_string(
        hide_password=False
    )
    try:
        yield engine
    finally:
        engine.dispose()
        if original_database_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = original_database_url


@pytest.fixture
def db_session(verified_test_engine: Engine) -> Iterator[Session]:
    with verified_test_engine.connect() as connection:
        outer_transaction = connection.begin()
        session = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            try:
                session.close()
            finally:
                if outer_transaction.is_active:
                    outer_transaction.rollback()


@pytest.fixture
def client(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestClient]:
    import app.core.database as app_database

    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "test-only-jwt-secret-for-integration-tests-0001",
    )
    application_engine = app_database.engine
    if not _is_expected_test_database(application_engine.url):
        pytest.exit(
            "Application Engine is not configured for yahweh_test; "
            "no HTTP requests were made",
            returncode=2,
        )

    def guard_application_connection(dialect, connection_record, cargs, cparams):
        if not _is_expected_test_database(application_engine.url):
            raise RuntimeError(
                "Application Engine refused a connection outside yahweh_test"
            )

    event.listen(
        application_engine,
        "do_connect",
        guard_application_connection,
    )
    try:
        from app.main import app

        get_db = app_database.get_db
        missing = object()
        previous_override = app.dependency_overrides.get(get_db, missing)

        def override_get_db() -> Iterator[Session]:
            yield db_session

        app.dependency_overrides[get_db] = override_get_db
        try:
            with TestClient(app) as test_client:
                marker = uuid4().hex
                credentials = {
                    "full_name": "Integration Fixture User",
                    "email": f"client-{marker}@example.test",
                    "password": f"test-only-password-{marker}",
                }
                registration = test_client.post(
                    "/api/v1/users/",
                    json=credentials,
                )
                if registration.status_code != 201:
                    pytest.fail("Could not register the integration client user")
                from app.models.user import User

                fixture_user = db_session.get(User, registration.json()["id"])
                if fixture_user is None:
                    pytest.fail("Could not load the integration client user")
                fixture_user.role = "admin"
                db_session.flush()
                setattr(test_client, "test_db_session", db_session)
                token_response = test_client.post(
                    "/api/v1/auth/token",
                    json={
                        "email": credentials["email"],
                        "password": credentials["password"],
                    },
                )
                if token_response.status_code != 200:
                    pytest.fail("Could not authenticate the integration client user")
                test_client.headers["Authorization"] = (
                    f"Bearer {token_response.json()['access_token']}"
                )
                yield test_client
        finally:
            if previous_override is missing:
                app.dependency_overrides.pop(get_db, None)
            else:
                app.dependency_overrides[get_db] = previous_override
    finally:
        event.remove(
            application_engine,
            "do_connect",
            guard_application_connection,
        )
