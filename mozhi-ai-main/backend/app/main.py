import os
import sys
import threading
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

# Robust path discovery for TamilVision AI
candidates = [
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "TamilVision-AI")),
    os.path.abspath(os.path.join(os.getcwd(), "TamilVision-AI")),
    os.path.abspath(os.path.join(os.getcwd(), "..", "TamilVision-AI")),
    r"c:\Users\srini\OneDrive\Desktop\moli AI AN\TamilVision-AI"
]
for c in candidates:
    if os.path.exists(c) and c not in sys.path:
        sys.path.insert(0, c)

try:
    from ml.monitoring.metrics_collector import collector
except ImportError:
    collector = None

from app.api.v1.router import router as api_v1_router
from app.core.config import get_settings
from app.core.database import Base, engine

settings = get_settings()
limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    def _warmup_models():
        try:
            from app.api.v1.router import get_tamilvision_pipeline
            get_tamilvision_pipeline()
        except Exception:
            pass
        try:
            from app.providers.nllb_provider import NLLBLocalProvider
            NLLBLocalProvider._ensure_loaded()
        except Exception:
            pass
        try:
            from app.providers.translation_provider import KhasiTrainedProvider, MultilingualTrainedProvider
            tr = KhasiTrainedProvider.get_translator()
            if tr is not None:
                tr._ensure_khasi_nllb()
            mtr = MultilingualTrainedProvider.get_translator()
            if mtr is not None:
                mtr._ensure_neural()
        except Exception:
            pass

    threading.Thread(target=_warmup_models, daemon=True).start()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI Multimodal Universal Translation Platform",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def telemetry_middleware(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000
    if collector:
        collector.record_request(request.url.path, response.status_code, duration_ms)
    return response


app.include_router(api_v1_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {"app": settings.APP_NAME, "docs": "/docs", "health": "/api/v1/health", "metrics": "/metrics"}


@app.get("/metrics")
@app.get("/api/v1/metrics")
async def prometheus_metrics():
    """
    Standard Prometheus metrics endpoint exposing HTTP request rates,
    stage latencies, cache hit ratios, and host system resource utilization.
    """
    if not collector:
        return Response(content="# Metrics collector unavailable\n", media_type="text/plain")
    return Response(
        content=collector.format_prometheus(),
        media_type="text/plain; version=0.0.4; charset=utf-8"
    )

