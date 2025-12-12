"""
Traces API - Handles both JSON and Protobuf OTLP formats
"""

from fastapi import APIRouter, Request, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Tuple
import httpx
import json
from datetime import datetime
from loguru import logger

from database.connection import get_db
from models import Organization, APIKey, UsageLog
from api.auth import validate_api_key, check_usage_limit
from core.config import settings
from schemas import UsageResponse

# Import protobuf support
try:
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
    PROTOBUF_AVAILABLE = True
except ImportError:
    PROTOBUF_AVAILABLE = False
    logger.warning("Protobuf support not available")

router = APIRouter(prefix="/v1/traces", tags=["Traces"])


def extract_span_count_from_protobuf(proto_data: bytes) -> int:
    """Extract span count from protobuf format"""
    if not PROTOBUF_AVAILABLE:
        return 1
    
    try:
        request = ExportTraceServiceRequest()
        request.ParseFromString(proto_data)
        
        total_spans = 0
        for resource_span in request.resource_spans:
            for scope_span in resource_span.scope_spans:
                total_spans += len(scope_span.spans)
        
        return total_spans
    except Exception as e:
        logger.warning(f"Failed to parse protobuf: {e}")
        return 1


def extract_span_count_from_json(trace_data: dict) -> int:
    """Extract span count from JSON format"""
    try:
        total_spans = 0
        for resource_span in trace_data.get("resourceSpans", []):
            for scope_span in resource_span.get("scopeSpans", []):
                spans = scope_span.get("spans", [])
                total_spans += len(spans)
        return total_spans
    except Exception as e:
        logger.warning(f"Failed to extract span count from JSON: {e}")
        return 1


@router.post("")
async def receive_traces(
    request: Request,
    auth: Tuple[Organization, APIKey] = Depends(validate_api_key),
    db: Session = Depends(get_db)
):
    """
    OTLP endpoint - handles both JSON and Protobuf formats
    """
    organization, api_key = auth
    
    # Get raw data and content type
    content_type = request.headers.get("content-type", "")
    body = await request.body()
    
    logger.debug(f"Received {len(body)} bytes from {organization.slug}, content-type: {content_type}")
    
    # Determine format and extract span count
    is_protobuf = "protobuf" in content_type or content_type == "application/x-protobuf"
    
    if is_protobuf:
        logger.info(f"Processing protobuf trace from {organization.slug}")
        span_count = extract_span_count_from_protobuf(body)
        
        # For protobuf, we forward as-is
        forward_body = body
        forward_content_type = "application/x-protobuf"
        
    else:
        # Try JSON
        try:
            trace_data = json.loads(body)
            logger.info(f"Processing JSON trace from {organization.slug}")
            span_count = extract_span_count_from_json(trace_data)
            
            # TODO: Enrich JSON with org metadata
            forward_body = json.dumps(trace_data).encode()
            forward_content_type = "application/json"
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to decode as JSON or Protobuf: {e}")
            raise HTTPException(
                status_code=400,
                detail="Invalid trace format. Expected JSON or Protobuf."
            )
    
    if span_count == 0:
        logger.info(f"Empty trace from {organization.slug}")
        return {
            "status": "ok",
            "message": "No spans in trace",
            "spans_received": 0
        }
    
    logger.info(f"Received {span_count} spans from {organization.slug}")
    
    # Check usage limit
    await check_usage_limit(organization, span_count)
    
    # Forward to Traceloop
    try:
        async with httpx.AsyncClient(timeout=settings.TRACELOOP_TIMEOUT) as client:
            response = await client.post(
                f"{settings.TRACELOOP_ENDPOINT}/v1/traces",
                headers={
                    "Authorization": f"Bearer {settings.TRACELOOP_API_KEY}",
                    "Content-Type": forward_content_type,
                },
                content=forward_body
            )
            
            if response.status_code not in [200, 202]:
                logger.error(
                    f"Traceloop returned {response.status_code}: {response.text[:200]}"
                )
            else:
                logger.info(f"Successfully forwarded to Traceloop")
    
    except Exception as e:
        logger.error(f"Failed to forward to Traceloop: {e}")
    
    # Log usage
    try:
        usage_log = UsageLog(
            organization_id=organization.id,
            api_key_id=api_key.id,
            span_count=span_count,
            timestamp=datetime.utcnow()
        )
        db.add(usage_log)
        
        organization.span_usage += span_count
        db.commit()
        
        logger.info(
            f"✅ Logged {span_count} spans from {organization.slug} "
            f"(usage: {organization.span_usage}/{organization.span_limit})"
        )
    
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to log usage: {e}")
    
    return {
        "status": "ok",
        "organization": organization.name,
        "spans_received": span_count,
        "usage": UsageResponse(
            current=organization.span_usage,
            limit=organization.span_limit,
            remaining=organization.remaining_spans,
            percentage=organization.usage_percentage
        )
    }


@router.get("/usage")
async def get_usage(
    auth: Tuple[Organization, APIKey] = Depends(validate_api_key)
):
    """Get current usage"""
    organization, _ = auth
    
    return {
        "organization": organization.name,
        "usage": UsageResponse(
            current=organization.span_usage,
            limit=organization.span_limit,
            remaining=organization.remaining_spans,
            percentage=organization.usage_percentage
        )
    }
