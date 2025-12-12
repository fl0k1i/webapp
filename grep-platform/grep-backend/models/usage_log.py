"""
Usage Log Model

Tracks span usage for billing and analytics.
"""

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Index, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database.connection import Base
import secrets


class UsageLog(Base):
    __tablename__ = "usage_logs"
    
    # Primary Key
    id = Column(
        String(50),
        primary_key=True,
        default=lambda: f"log_{secrets.token_hex(12)}",
        comment="Unique log ID"
    )
    
    # Foreign Key
    organization_id = Column(
        String(50),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Organization ID"
    )
    
    # Usage Data
    span_count = Column(
        Integer,
        default=0,
        nullable=False,
        comment="Number of spans in this batch"
    )
    
    # Timestamp
    timestamp = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True,
        comment="When this usage occurred"
    )
    
    # Optional Metadata
    api_key_id = Column(
        String(50),
        nullable=True,
        comment="Which API key was used"
    )
    app_name = Column(
        String(255),
        nullable=True,
        comment="Application name from trace"
    )
    endpoint = Column(
        String(500),
        nullable=True,
        comment="Endpoint that was traced"
    )
    trace_id = Column(
        String(100),
        nullable=True,
        comment="OpenTelemetry trace ID"
    )
    
    # Relationships
    organization = relationship("Organization", back_populates="usage_logs")
    
    # Composite Indexes for efficient queries
    __table_args__ = (
        Index('ix_usage_org_timestamp', 'organization_id', 'timestamp'),
        Index('ix_usage_timestamp', 'timestamp'),
    )
    
    def __repr__(self):
        return f""
