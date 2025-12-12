"""
Health Check Endpoints
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.connection import get_db, check_db_connection
from core.config import settings
from schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(db: Session = Depends(get_db)):
    """
    Health check endpoint
    
    Checks:
    - API is running
    - Database is reachable
    """
    db_status = "connected" if check_db_connection() else "disconnected"
    
    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        version=settings.APP_VERSION,
        database=db_status
    )


@router.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health"
    }
