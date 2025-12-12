"""
Pydantic Schemas for API Request/Response validation
"""

from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from enum import Enum


# Organization Schemas
class PlanType(str, Enum):
    FREE = "free"
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Organization name")
    plan: PlanType = Field(default=PlanType.FREE, description="Subscription plan")
    
    @validator('name')
    def name_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError('Organization name cannot be empty')
        return v.strip()


class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    plan: str
    span_limit: int
    span_usage: int
    usage_percentage: float
    remaining_spans: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# API Key Schemas
class APIKeyCreate(BaseModel):
    name: Optional[str] = Field(None, max_length=255, description="Optional key name")


class APIKeyResponse(BaseModel):
    id: str
    key: str
    name: Optional[str]
    organization_id: str
    created_at: datetime
    last_used_at: Optional[datetime]
    expires_at: Optional[datetime]
    is_active: bool
    
    class Config:
        from_attributes = True


class APIKeyBasicResponse(BaseModel):
    """Response without the full key (for listing)"""
    id: str
    key_prefix: str  # Only first 20 chars
    name: Optional[str]
    created_at: datetime
    last_used_at: Optional[datetime]
    is_active: bool
    
    @classmethod
    def from_api_key(cls, api_key):
        return cls(
            id=api_key.id,
            key_prefix=api_key.key[:20] + "...",
            name=api_key.name,
            created_at=api_key.created_at,
            last_used_at=api_key.last_used_at,
            is_active=api_key.is_active
        )


# Organization Creation Response
class OrganizationCreateResponse(BaseModel):
    organization: OrganizationResponse
    api_key: APIKeyResponse


# Usage Response
class UsageResponse(BaseModel):
    current: int
    limit: int
    remaining: int
    percentage: float


# Health Check
class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    redis: Optional[str] = None
