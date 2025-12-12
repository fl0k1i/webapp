"""
Core Configuration using Pydantic Settings

Reads from environment variables with validation and defaults.
"""

from pydantic_settings import BaseSettings
from pydantic import Field, PostgresDsn, RedisDsn
from typing import Optional
import secrets


class Settings(BaseSettings):
    """Application Settings"""
    
    # Application
    APP_NAME: str = "Grep Backend"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(default="development", pattern="^(development|staging|production)$")
    DEBUG: bool = Field(default=True)
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    
    # Security
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    API_KEY_PREFIX: str = "grep_"
    
    # CORS
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="Comma-separated list of allowed origins"
    )
    
    # Database
    DATABASE_URL: str = Field(
        default="postgresql://grep:changeme@localhost:5432/grep",
        description="PostgreSQL connection string"
    )
    DB_ECHO: bool = False  # Log SQL queries
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    
    # Redis
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string"
    )
    REDIS_KEY_PREFIX: str = "grep:"
    
    # Traceloop Configuration
    TRACELOOP_API_KEY: str = Field(
        ...,  # Required
        description="Your Traceloop master API key"
    )
    TRACELOOP_ENDPOINT: str = Field(
        default="https://api.traceloop.com",
        description="Traceloop API endpoint"
    )
    TRACELOOP_TIMEOUT: int = 30  # seconds
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 100
    
    # Usage Limits (default for free tier)
    DEFAULT_SPAN_LIMIT: int = 10000  # 10K spans/month for free tier
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: Optional[str] = None  # If set, logs to file
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
