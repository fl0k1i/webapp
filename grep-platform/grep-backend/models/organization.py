"""
Organization Model

Represents a customer organization in the Grep platform.
"""

from sqlalchemy import Column, String, Integer, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from database.connection import Base
import secrets
import enum


class PlanType(str, enum.Enum):
    """Subscription plans"""
    FREE = "free"
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class Organization(Base):
    __tablename__ = "organizations"
    
    # Primary Key
    id = Column(
        String(50),
        primary_key=True,
        default=lambda: f"org_{secrets.token_hex(12)}",
        comment="Unique organization ID"
    )
    
    # Basic Info
    name = Column(String(255), nullable=False, comment="Organization display name")
    slug = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
        comment="URL-safe identifier"
    )
    
    # Subscription
    plan = Column(
        SQLEnum(PlanType),
        default=PlanType.FREE,
        nullable=False,
        comment="Current subscription plan"
    )
    
    # Usage Limits & Tracking
    span_limit = Column(
        Integer,
        default=10000,
        nullable=False,
        comment="Maximum spans per month"
    )
    span_usage = Column(
        Integer,
        default=0,
        nullable=False,
        comment="Current month span usage"
    )
    
    # Timestamps
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        comment="Creation timestamp"
    )
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
        comment="Last update timestamp"
    )
    usage_reset_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        comment="When usage was last reset"
    )
    
    # Status
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="Whether org is active"
    )
    
    # Relationships
    api_keys = relationship(
        "APIKey",
        back_populates="organization",
        cascade="all, delete-orphan",
        lazy="select"
    )
    usage_logs = relationship(
        "UsageLog",
        back_populates="organization",
        cascade="all, delete-orphan",
        lazy="select"
    )
    
    def __repr__(self):
        return f""
    
    @property
    def usage_percentage(self) -> float:
        """Calculate usage as percentage of limit"""
        if self.span_limit == 0:
            return 0.0
        return (self.span_usage / self.span_limit) * 100
    
    @property
    def is_over_limit(self) -> bool:
        """Check if organization has exceeded span limit"""
        return self.span_usage >= self.span_limit
    
    @property
    def remaining_spans(self) -> int:
        """Calculate remaining spans"""
        return max(0, self.span_limit - self.span_usage)
