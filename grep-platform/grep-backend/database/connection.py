"""
Database connection and session management
"""

from typing import Generator
import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from sqlalchemy.exc import SQLAlchemyError

from core.config import settings
from loguru import logger as loguru_logger

# Use loguru for app logs, but also keep a stdlib logger for SQLAlchemy if needed
logger = logging.getLogger(__name__)

# Create engine based on environment
if settings.ENVIRONMENT == "production":
    # Production: use connection pooling
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,  # Verify connections before using
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        echo=settings.DB_ECHO,
    )
else:
    # Development: simpler setup
    engine = create_engine(
        settings.DATABASE_URL,
        echo=settings.DB_ECHO,
    )

# Session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)

# Base class for models
Base = declarative_base()


# Database session dependency for FastAPI
def get_db() -> Generator[Session, None, None]:
    """
    Database session dependency

    Usage in FastAPI routes:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Initialize database (create tables)
def init_db() -> None:
    """
    Initialize database - create all tables

    Call this on application startup.
    """
    try:
        # Import your modules so Base.metadata knows about them.
        # Adjust these imports to match your project structure.
        # Example: from models import organization, api_key, usage_log
        from models import organization, api_key, usage_log  # keep or adjust as needed

        Base.metadata.create_all(bind=engine)
        loguru_logger.info("✅ Database tables created successfully")
    except Exception as e:
        loguru_logger.error(f"❌ Failed to initialize database: {e}")
        raise


# Health check
def check_db_connection() -> bool:
    """Check if database is reachable"""
    try:
        # Use engine.connect() and wrap SQL with text() to satisfy SQLAlchemy 2.x
        with engine.connect() as conn:
            # exec_driver_sql is also acceptable: conn.exec_driver_sql("SELECT 1")
            conn.execute(text("SELECT 1"))
            # No commit required for a SELECT
        return True
    except SQLAlchemyError as e:
        loguru_logger.error(f"Database connection failed: {e}")
        return False
