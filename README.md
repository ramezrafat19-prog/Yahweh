# Yahweh Restaurant Platform

Yahweh is a full-stack restaurant ordering application with a React frontend
and FastAPI backend. The current submission scope includes authentication,
menu and category browsing, product details, a persistent cart, checkout,
Cash on Delivery order/payment creation, and customer order history.

## Technologies

- Frontend: React, React Router, Vite
- Backend: FastAPI, SQLAlchemy, Pydantic, Alembic
- Database: PostgreSQL
- Authentication: JWT bearer tokens

## Architecture

- `frontend/`: customer-facing React application
- `backend/app/`: FastAPI application, routes, schemas, models, and services
- `backend/migrations/`: Alembic database migrations
- `backend/tests/integration/`: integration test suite
- `docs/`: additional project documentation

## Prerequisites

- Python 3.11 or compatible supported Python 3 runtime
- PostgreSQL
- Node.js and npm

## Backend setup

From Windows Command Prompt or PowerShell at the repository root:

```text
cd backend
python -m venv venv
```

Activate the environment in Windows Command Prompt:

```text
venv\Scripts\activate.bat
```

Or in PowerShell:

```text
venv\Scripts\Activate.ps1
```

Then install:

```text
pip install -r requirements.txt
```

Configure environment variables locally (do not commit secret values):

- `DATABASE_URL`: PostgreSQL SQLAlchemy connection URL for the intended
  database.
- `JWT_SECRET_KEY`: required JWT signing secret. It must contain at least
  32 UTF-8 bytes; no actual secret is included in this repository.

Use a PostgreSQL database that you are authorized to access. `yahweh_db` is
not used for this test-submission workflow. Database migration/setup is
separate from application startup; use `alembic upgrade head` only when you
intend to apply migrations to an authorized configured database. No migration
or database setup was performed during final verification.

Start the API from `backend/` in Windows Command Prompt or PowerShell:

```text
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Frontend setup

From Windows Command Prompt or PowerShell at the repository root:

```text
cd frontend
npm install
npm run dev
```

Create an untracked local frontend environment file if needed:

```text
VITE_API_BASE_URL=<backend-origin>
```

The value is the backend origin only, for example `http://127.0.0.1:8000`,
without `/api/v1`. Do not place credentials or JWT secrets in `VITE_`
variables.

## API documentation

With the backend running, FastAPI documentation is available at:

- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## Backend tests

The integration test configuration is under `backend/pytest.ini` and
`backend/tests/integration/`. Run tests only against an explicitly configured
test database that you are authorized to use:

```text
cd backend
python -m pytest
```

Some test suites include database operations and should not be run against a
production or shared database.

Final verification status: frontend lint passed and the frontend production
build passed. Backend test collection completed and 109 tests were collected;
the backend tests were not executed.

## Frontend checks

From `frontend/`:

```text
npm run lint
npm run build
```

## Payment scope

Checkout supports Cash on Delivery only. The backend creates a pending payment
record; there is no card processing or real payment gateway integration.
