"""
Grep Client - Main SDK interface
"""

import os
from typing import Optional
import warnings
from urllib.parse import quote

try:
    from traceloop.sdk import Traceloop
except ImportError:
    raise ImportError(
        "Grep SDK requires traceloop-sdk. Install it with:\n"
        "pip install traceloop-sdk>=0.49.2"
    )


class Grep:
    """Grep SDK - LLM Observability"""
    
    _initialized = False
    _api_key: Optional[str] = None
    _collector_endpoint: Optional[str] = None
    
    @classmethod
    def init(
        cls,
        api_key: Optional[str] = None,
        collector_endpoint: Optional[str] = None,
        disable_batch: bool = False,
        app_name: Optional[str] = None,
    ):
        """Initialize Grep telemetry"""
        
        if cls._initialized:
            warnings.warn("⚠️  Grep is already initialized. Skipping re-initialization.")
            return
        
        cls._api_key = api_key or os.getenv("GREP_API_KEY")
        
        if not cls._api_key:
            raise ValueError(
                "Grep API key is required!\n\n"
                "Provide it in one of two ways:\n"
                "  1. Pass as parameter: Grep.init(api_key='grep_xxxxx')\n"
                "  2. Set environment variable: export GREP_API_KEY='grep_xxxxx'\n\n"
                "Get your API key at: http://localhost:3000/settings/api-keys"
            )
        
        if not cls._api_key.startswith("grep_"):
            raise ValueError(
                "Invalid Grep API key format!\n"
                "API keys should start with 'grep_'"
            )
        
        if not collector_endpoint:
            collector_endpoint = os.getenv(
                "GREP_COLLECTOR_ENDPOINT",
                "http://localhost:9000"
            )
        
        cls._collector_endpoint = collector_endpoint
        
        # CRITICAL: Set OpenTelemetry environment variables BEFORE Traceloop.init
        # This tells the OTLP exporter where to send traces
        os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = collector_endpoint
        os.environ["OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"] = f"{collector_endpoint}/v1/traces"
        os.environ["OTEL_EXPORTER_OTLP_PROTOCOL"] = "http/protobuf"
        
        # Add authorization header
        header_value = f"Bearer {cls._api_key}"
        os.environ["OTEL_EXPORTER_OTLP_HEADERS"] = f"authorization={quote(header_value, safe='')}"
        
        # Also set Traceloop-specific vars (legacy)
        os.environ["TRACELOOP_BASE_URL"] = collector_endpoint
        os.environ["TRACELOOP_HEADERS"] = f"authorization={quote(header_value, safe='')}"
        
        try:
            Traceloop.init(
                app_name=app_name or "grep-app",
                disable_batch=disable_batch,
                api_endpoint=f"{collector_endpoint}/v1/traces",
            )
        except Exception as e:
            warnings.warn(
                f"Could not connect to Grep collector: {str(e)}\n"
                f"Traces will be sent when collector is available at: {collector_endpoint}"
            )
        
        cls._initialized = True
        
        print("✅ Grep initialized successfully!")
        print(f"📊 Collector: {collector_endpoint}")
        print(f"🔑 API Key: {cls._api_key[:15]}...")
        print(f"📈 View traces: http://localhost:3000/traces")
    
    @classmethod
    def set_association_properties(cls, properties: dict):
        if not cls._initialized:
            raise RuntimeError("Grep not initialized! Call Grep.init() first.")
        return Traceloop.set_association_properties(properties)
    
    @classmethod
    def shutdown(cls):
        if not cls._initialized:
            return
        try:
            print("👋 Grep shutdown initiated...")
            cls._initialized = False
            print("✅ Grep shutdown complete")
        except Exception as e:
            print(f"⚠️  Error during Grep shutdown: {e}")
    
    @classmethod
    def is_initialized(cls) -> bool:
        return cls._initialized
    
    @classmethod
    def get_collector_endpoint(cls) -> Optional[str]:
        return cls._collector_endpoint
