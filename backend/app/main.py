
import os

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request

from app.api.auth import router as auth_router
from app.api.admin_orders import router as admin_orders_router
from app.api.addresses import router as addresses_router
from app.api.allergens import router as allergens_router
from app.api.categories import router as categories_router
from app.api.chunks import router as chunks_router
from app.api.conversations import router as conversations_router
from app.api.documents import router as documents_router
from app.api.ingredients import router as ingredients_router
from app.api.messages import router as messages_router
from app.api.menu_items import router as menu_items_router
from app.api.order_items import router as order_items_router
from app.api.orders import router as orders_router
from app.api.payments import router as payments_router
from app.api.reservations import router as reservations_router
from app.api.restaurant_tables import router as restaurant_tables_router
from app.api.users import router as users_router
from app.core.security import get_current_user, get_jwt_secret
from app.services.exceptions import OwnershipViolationError


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    get_jwt_secret()
    yield


app = FastAPI(
    title="Yahweh API",
    description="Restaurant Management and AI Platform",
    version="1.0.0",
    lifespan=lifespan,
)

local_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
production_origin = os.getenv("FRONTEND_ORIGIN")
allowed_origins = list(local_origins)
if production_origin:
    normalized_origin = production_origin.strip().rstrip("/")
    if normalized_origin and normalized_origin not in allowed_origins:
        allowed_origins.append(normalized_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(OwnershipViolationError)
async def ownership_violation_handler(
    _: Request,
    error: OwnershipViolationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"detail": str(error)},
    )


# API Routers
app.include_router(
    auth_router,
    prefix="/api/v1",
)
app.include_router(
    admin_orders_router,
    prefix="/api/v1",
)
app.include_router(
    users_router,
    prefix="/api/v1"
)
protected_dependencies = [Depends(get_current_user)]
app.include_router(
    addresses_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    allergens_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    categories_router,
    prefix="/api/v1",
)
app.include_router(
    ingredients_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    menu_items_router,
    prefix="/api/v1",
)
app.include_router(
    restaurant_tables_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    reservations_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    orders_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    order_items_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    payments_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    documents_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    chunks_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    conversations_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)
app.include_router(
    messages_router,
    prefix="/api/v1",
    dependencies=protected_dependencies,
)

@app.get("/")
def home():
    return {
        "message": "Welcome to Yahweh Backend!",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {"status": "OK"}
