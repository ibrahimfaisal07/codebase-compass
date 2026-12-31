# Run from project root: python -m uvicorn app.main:app --reload

from fastapi import FastAPI

from app.api.health import router as health_router
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
)

app.include_router(health_router)


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "message": f"{settings.app_name} API is running very nicely :)", 
        "docs": "/docs", 
        "health": "/health"
    }