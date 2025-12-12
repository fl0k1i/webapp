"""
Organizations API

Endpoints for managing organizations and API keys.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from loguru import logger
import re

from database.connection import get_db
from models import Organization, APIKey, PlanType
from schemas import (
    OrganizationCreate,
    OrganizationResponse,
    OrganizationCreateResponse,
    APIKeyCreate,
    APIKeyResponse,
    APIKeyBasicResponse
)
from api.auth import validate_api_key

router = APIRouter(prefix="/v1/organizations", tags=["Organizations"])


def slugify(text: str) -> str:
    """Convert text to URL-safe slug"""
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    text = text.strip('-')
    return text[:50]


@router.post("/", response_model=OrganizationCreateResponse, status_code=201)
async def create_organization(
    org_data: OrganizationCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new organization with default API key
    
    Returns:
        - Organization details
        - First API key (save this!)
    """
    try:
        # Create slug from name
        slug = slugify(org_data.name)
        
        # Check if slug exists
        existing = db.query(Organization).filter(
            Organization.slug == slug
        ).first()
        
        if existing:
            # Append counter to make unique
            counter = 1
            while True:
                new_slug = f"{slug}-{counter}"
                exists = db.query(Organization).filter(
                    Organization.slug == new_slug
                ).first()
                if not exists:
                    slug = new_slug
                    break
                counter += 1
        
        # Set span limit based on plan
        span_limits = {
            PlanType.FREE: 10_000,
            PlanType.STARTER: 100_000,
            PlanType.PRO: 1_000_000,
            PlanType.ENTERPRISE: 10_000_000
        }
        
        # Create organization
        org = Organization(
            name=org_data.name,
            slug=slug,
            plan=org_data.plan,
            span_limit=span_limits[org_data.plan]
        )
        db.add(org)
        db.flush()  # Get org.id without committing
        
        # Generate API key
        api_key_value = APIKey.generate_key(slug)
        api_key = APIKey(
            key=api_key_value,
            name=f"{org_data.name} - Default Key",
            organization_id=org.id
        )
        db.add(api_key)
        db.commit()
        db.refresh(org)
        db.refresh(api_key)
        
        logger.info(f"Created organization: {org.slug} ({org.id})")
        
        return OrganizationCreateResponse(
            organization=OrganizationResponse.from_orm(org),
            api_key=APIKeyResponse.from_orm(api_key)
        )
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create organization: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create organization: {str(e)}"
        )


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: str,
    db: Session = Depends(get_db)
):
    """Get organization details"""
    org = db.query(Organization).filter(
        Organization.id == org_id
    ).first()
    
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    
    return OrganizationResponse.from_orm(org)


@router.get("/{org_id}/keys", response_model=List[APIKeyBasicResponse])
async def list_api_keys(
    org_id: str,
    db: Session = Depends(get_db)
):
    """
    List all API keys for an organization
    
    Note: Full keys are not shown for security. Use create endpoint to get full key.
    """
    keys = db.query(APIKey).filter(
        APIKey.organization_id == org_id,
        APIKey.is_active == True
    ).all()
    
    return [APIKeyBasicResponse.from_api_key(key) for key in keys]


@router.post("/{org_id}/keys", response_model=APIKeyResponse, status_code=201)
async def create_api_key(
    org_id: str,
    key_data: APIKeyCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new API key for an organization
    
    WARNING: The full API key is only shown once. Save it securely!
    """
    # Check if org exists
    org = db.query(Organization).filter(
        Organization.id == org_id
    ).first()
    
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    
    try:
        # Generate key
        api_key_value = APIKey.generate_key(org.slug)
        api_key = APIKey(
            key=api_key_value,
            name=key_data.name or f"{org.name} - API Key",
            organization_id=org_id
        )
        db.add(api_key)
        db.commit()
        db.refresh(api_key)
        
        logger.info(f"Created API key for org {org.slug}: {api_key.id}")
        
        return APIKeyResponse.from_orm(api_key)
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create API key: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create API key: {str(e)}"
        )


@router.delete("/{org_id}/keys/{key_id}", status_code=204)
async def deactivate_api_key(
    org_id: str,
    key_id: str,
    db: Session = Depends(get_db)
):
    """
    Deactivate an API key
    
    Note: Keys are not deleted, just marked inactive.
    """
    api_key = db.query(APIKey).filter(
        APIKey.id == key_id,
        APIKey.organization_id == org_id
    ).first()
    
    if not api_key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    try:
        api_key.is_active = False
        db.commit()
        logger.info(f"Deactivated API key: {key_id}")
        return None
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to deactivate key: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to deactivate key: {str(e)}"
        )
