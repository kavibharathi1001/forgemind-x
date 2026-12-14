from __future__ import annotations

import logging
import os
import re
import time
import uuid
from collections import defaultdict, deque
from typing import Deque, Dict

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sqlalchemy import text

from app.api.auth_routes import auth_router
from app.api.routes import router
from app.core.config import load_backend_env
from app.core.guardrails import InputGuardrailError
from app.core.llm_gateway import LLMGatewayError
from app.db.database import get_session_factory, init_db
from app.services.search_router import search_router

load_backend_env()

_SECRET_PATTERN = re.compile(r"(gsk_[A-Za-z0-9_\-]+|tvly-[A-Za-z0-9_\-]+|BSA[A-Za-z0-9_\-]+)")


class SecretScrubbingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _SECRET_PATTERN.sub("[REDACTED]", record.msg)
        return True


logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
for handler in logging.getLogger().handlers:
    handler.addFilter(SecretScrubbingFilter())

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="ForgeMind X", version="2.0.0", lifespan=lifespan)

# CORS from ALLOWED_ORIGINS env var
raw_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Lightweight per-IP rate limiting
_RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
_ip_buckets: Dict[str, Deque[float]] = defaultdict(deque)


@app.middleware("http")
async def request_context_and_rate_limit(request: Request, call_next):
    request.state.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]

    if request.url.path.startswith("/startup-workflow") and _RATE_LIMIT_PER_MIN > 0:
        forwarded = request.headers.get("X-Forwarded-For", "")
        client_ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
        now = time.monotonic()
        bucket = _ip_buckets[client_ip]
        while bucket and (now - bucket[0]) > 60.0:
            bucket.popleft()
        if len(bucket) >= _RATE_LIMIT_PER_MIN:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please try again in a minute."},
            )
        bucket.append(now)

    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.exception_handler(LLMGatewayError)
async def llm_gateway_exception_handler(request: Request, exc: LLMGatewayError):
    msg = _SECRET_PATTERN.sub("[REDACTED]", str(exc))
    is_rate_limit = "429" in msg or "rate limit" in msg.lower()
    status_code = 429 if is_rate_limit else 503
    code = "RATE_LIMITED" if is_rate_limit else "LLM_UNAVAILABLE"
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": msg, "code": code},
    )


@app.exception_handler(InputGuardrailError)
async def input_guardrail_exception_handler(request: Request, exc: InputGuardrailError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "detail": exc.detail, "error": exc.detail, "code": "INVALID_INPUT"},
    )


app.include_router(auth_router)
app.include_router(router)


@app.get("/")
def root():
    return {"message": "ForgeMind X Backend Running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    load_backend_env()
    groq_key_ok = bool(os.getenv("GROQ_API_KEY"))
    groq_model_ok = bool(os.getenv("GROQ_MODEL") or os.getenv("GROQ_MODEL_PRIMARY"))
    if not groq_key_ok:
        return JSONResponse(
            status_code=503,
            content={"ready": False, "reason": "GROQ_API_KEY not configured"},
        )
    if not groq_model_ok:
        return JSONResponse(
            status_code=503,
            content={"ready": False, "reason": "GROQ_MODEL not configured"},
        )
    try:
        factory = get_session_factory()
        async with factory() as db:
            await db.execute(text("SELECT 1"))
    except Exception as exc:
        return JSONResponse(
            status_code=503,
            content={"ready": False, "reason": f"Database check failed: {type(exc).__name__}"},
        )
    return {
        "ready": True,
        "groq_configured": True,
        "database_connected": True,
        "search_circuits": search_router.get_circuit_states(),
    }
