from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.session import get_db

router = APIRouter(tags=["health"])

class HealthResponse(BaseModel):
    status: str
    app: str
    database: str


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    settings = get_settings()

    db_status = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = False

    return HealthResponse(
        status="ok" if db_status else "degraded", 
        app=settings.app_name, 
        database="error" if not db_status else "ok"
    )
