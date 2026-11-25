
from fastapi import FastAPI

from app.api.allergens import router as allergens_router
from app.api.categories import router as categories_router

from app.api.ingredients import router as ingredients_router

from app.api.menu_items import router as menu_items_router

app = FastAPI(
    title="Yahweh API",
    description="Restaurant Management and AI Platform",
    version="1.0.0"
)


# API Routers
app.include_router(
    allergens_router,
    prefix="/api/v1"
)
app.include_router(
    categories_router,
    prefix="/api/v1"
)
app.include_router(
    ingredients_router,
    prefix="/api/v1"
)
app.include_router(
    menu_items_router,
    prefix="/api/v1"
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
