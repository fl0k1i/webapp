"""
Authentication & Authorization

Validates Grep API keys and provides organization context.
"""

from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Optional, Tuple
from datetime import datetime
from loguru import logger

from database.connection import get_db
from models import APIKey, Organization


class AuthError(HTTPException):
    """Custom authentication error"""
    def __init__(self, detail: str, status_code: int = 401):
        super().__init__(status_code=status_code, detail=detail)


async def get_api_key_from_header(
    authorization: Optional[str] = Header(None)
) -> str:
    """
    Extract API key from Authorization header
    
    Expected format: "Bearer grep_org_xxxxx"
    """
    if not authorization:
        raise AuthError(
            detail="Missing Authorization header. Include: Authorization: Bearer ",
            status_code=401
        )
    
    if not authorization.startswith("Bearer "):
        raise AuthError(
            detail="Invalid Authorization format. Use: Authorization: Bearer ",
            status_code=401
        )
    
    api_key = authorization.replace("Bearer ", "").strip()
    
    if not api_key:
        raise AuthError(detail="API key is empty", status_code=401)
    
    return api_key


async def validate_api_key(
    api_key: str = Depends(get_api_key_from_header),
    db: Session = Depends(get_db)
) -> Tuple[Organization, APIKey]:
    """
    Validate API key and return organization + key
    
    Returns:
        Tuple of (Organization, APIKey)
    
    Raises:
        AuthError: If key is invalid, expired, or org is inactive
    """
    
    # Validate key format
    if not api_key.startswith("grep_"):
        raise AuthError(
            detail="Invalid API key format. Keys must start with 'grep_'",
            status_code=401
        )
    
    # Query database for key
    try:
        api_key_obj = db.query(APIKey).filter(
            APIKey.key == api_key
        ).first()
    except Exception as e:
        logger.error(f"Database error during auth: {e}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error during authentication"
        )
    
    if not api_key_obj:
        logger.warning(f"Invalid API key attempted: {api_key[:20]}...")
        raise AuthError(
            detail="Invalid API key. Check your key at http://localhost:3000/settings/api-keys",
            status_code=401
        )
    
    # Check if key is active
    if not api_key_obj.is_active:
        raise AuthError(
            detail="API key has been deactivated. Contact support or create a new key.",
            status_code=401
        )
    
    # Check if key has expired
    if api_key_obj.is_expired:
        raise AuthError(
            detail=f"API key expired on {api_key_obj.expires_at}. Please create a new key.",
            status_code=401
        )
    
    # Get organization
    organization = db.query(Organization).filter(
        Organization.id == api_key_obj.organization_id
    ).first()
    
    if not organization:
        logger.error(f"Organization not found for API key: {api_key_obj.id}")
        raise AuthError(
            detail="Organization not found. Contact support.",
            status_code=401
        )
    
    # Check if organization is active
    if not organization.is_active:
        raise AuthError(
            detail="Organization account is inactive. Contact support.",
            status_code=403
        )
    
    # Update last_used_at timestamp (async, don't wait)
    try:
        api_key_obj.last_used_at = datetime.utcnow()
        db.commit()
    except Exception as e:
        logger.warning(f"Failed to update last_used_at: {e}")
        db.rollback()
    
    logger.info(f"Authenticated: {organization.slug} (key: {api_key_obj.id})")
    
    return organization, api_key_obj


async def check_usage_limit(
    organization: Organization,
    required_spans: int = 1
) -> None:
    """
    Check if organization has capacity for more spans
    
    Raises:
        HTTPException: If over limit
    """
    if organization.is_over_limit:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Span limit exceeded",
                "message": f"Your organization has used {organization.span_usage}/{organization.span_limit} spans this month.",
                "current_usage": organization.span_usage,
                "limit": organization.span_limit,
                "plan": organization.plan.value,
                "upgrade_url": "http://localhost:3000/settings/billing"
            }
        )
    
    # Check if this request would exceed limit
    if organization.span_usage + required_spans > organization.span_limit:
        remaining = organization.remaining_spans
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Insufficient span capacity",
                "message": f"This request requires {required_spans} spans, but you only have {remaining} remaining.",
                "current_usage": organization.span_usage,
                "limit": organization.span_limit,
                "remaining": remaining
            }
        )
