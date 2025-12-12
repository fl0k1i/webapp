"""
API Key Model

Represents authentication keys for organizations.
"""

from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from database.connection import Base
import secrets


class APIKey(Base):
    __tablename__ = "api_keys"
    
    # Primary Key
    id = Column(
        String(50),
        primary_key=True,
        default=lambda: f"key_{secrets.token_hex(12)}",
        comment="Unique key ID"
    )
    
    # The actual API key (indexed for fast lookup)
    key = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="The actual API key value"
    )
    
    # Optional name for the key
    name = Column(
        String(255),
        nullable=True,
        comment="Optional descriptive name"
    )
    
    # Foreign Key
    organization_id = Column(
        String(50),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Organization this key belongs to"
    )
    
    # Timestamps
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        comment="Creation timestamp"
    )
    last_used_at = Column(
        DateTime,
        nullable=True,
        comment="Last time this key was used"
    )
    expires_at = Column(
        DateTime,
        nullable=True,
        comment="Optional expiration date"
    )
    
    # Status
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="Whether key is active"
    )
    
    # Relationships
    organization = relationship("Organization", back_populates="api_keys")
    
    # Indexes
    __table_args__ = (
        Index('ix_apikey_org_active', 'organization_id', 'is_active'),
    )
    
    def __repr__(self):
        return f""
    
    @staticmethod
    def generate_key(org_slug: str) -> str:
        """
        Generate a new API key
        
        Format: grep_{org_slug}_{random_32_chars}
        """
        random_part = secrets.token_urlsafe(32)
        return f"grep_{org_slug}_{random_part}"
    
    @property
    def is_expired(self) -> bool:
        """Check if key has expired"""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
    
    @property
    def is_valid(self) -> bool:
        """Check if key is valid (active and not expired)"""
        return self.is_active and not self.is_expired
