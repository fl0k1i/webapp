"""
Grep Backend - Main Application

FastAPI application for LLM observability platform.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from loguru import logger
import sys

from core.config import settings
from database.connection import init_db, check_db_connection
from api import organizations, traces, health


# Configure logging
logger.remove()  # Remove default handler
logger.add(
    sys.stdout,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
    level=settings.LOG_LEVEL
)

if settings.LOG_FILE:
    logger.add(
        settings.LOG_FILE,
        rotation="500 MB",
        retention="10 days",
        level=settings.LOG_LEVEL
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan events
    
    Runs on startup and shutdown.
    """
    # Startup
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    
    # Initialize database
    try:
        init_db()
        if check_db_connection():
            logger.info("✅ Database connected")
        else:
            logger.warning("⚠️  Database connection issues")
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise
    
    # Check Traceloop configuration
    if settings.TRACELOOP_API_KEY:
        logger.info(f"✅ Traceloop configured: {settings.TRACELOOP_ENDPOINT}")
    else:
        logger.warning("⚠️  TRACELOOP_API_KEY not set!")
    
    logger.info(f"✅ Server ready on {settings.HOST}:{settings.PORT}")
    
    yield
    
    # Shutdown
    logger.info("👋 Shutting down Grep Backend")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="LLM Observability Platform - Backend API",
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,  # Disable docs in production
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan
)


# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catch all exceptions and return proper JSON error
    """
    logger.error(f"Unhandled exception: {exc}")
    logger.exception(exc)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


# Include routers
app.include_router(health.router)
app.include_router(organizations.router)
app.include_router(traces.router)


# Run with uvicorn
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        workers=1 if settings.DEBUG else settings.WORKERS,
        log_level=settings.LOG_LEVEL.lower()
    )
