"""
ASGI Entry Point for NuxBill (Hypercorn/Uvicorn)
Mounts the legacy Flask app inside FastAPI for a "Strangler Fig" migration.
"""

import os
from fastapi import FastAPI, Request, Response
from fastapi.middleware.wsgi import WSGIMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from app import create_app
from app.auth_bridge import AuthBridge

# 1. Initialize Legacy Flask App
flask_app = create_app()

from contextlib import asynccontextmanager
from prometheus_fastapi_instrumentator import Instrumentator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.cors import CORSMiddleware

instrumentator = Instrumentator()
limiter = Limiter(key_func=get_remote_address, default_limits=["200/hour"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Metrics
    instrumentator.expose(app)
    yield
    # Shutdown


# 2. Initialize New FastAPI App
fastapi_app = FastAPI(
    title="NuxBill API",
    description="Next-Gen Async API for NuxBill SaaS",
    version="2.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# --- Security Hardening ---

# 1. Rate Limiting (DDoS Protection) — applied globally via middleware
fastapi_app.state.limiter = limiter
fastapi_app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
fastapi_app.add_middleware(SlowAPIMiddleware)

# 2. Trusted Host (Prevent Host Header Injection)
# Load from env: ALLOWED_HOSTS=wifi.example.com,api.example.com
_allowed_hosts = os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
_allowed_hosts = [h.strip() for h in _allowed_hosts if h.strip()]
fastapi_app.add_middleware(TrustedHostMiddleware, allowed_hosts=_allowed_hosts)

# 3. CORS (Prevent browser-based hijacking)
# Load from env: CORS_ORIGINS=https://wifi.example.com,http://localhost
_cors_origins = os.environ.get(
    "CORS_ORIGINS", "http://localhost,http://localhost:8080"
).split(",")
_cors_origins = [o.strip() for o in _cors_origins if o.strip()]

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Cookie", "X-Requested-With"],
)

# --- Register V2 Routes ---
from app.api.v2 import api_router

fastapi_app.include_router(api_router, prefix="/api/v2")


# --- Auth Middleware (populates request.state.user for info only) ---
class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Populate user context for logging/metrics (NOT for auth enforcement)
        # Auth enforcement is done via Depends(require_auth) on each endpoint
        token = request.cookies.get("nuxbill_jwt")
        if not token:
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]

        if token:
            user_data = AuthBridge.decode_token(token)
            request.state.user = user_data
        else:
            request.state.user = None

        response = await call_next(request)
        return response


fastapi_app.add_middleware(AuthMiddleware)


# 3. Health Check (system status only — no user info leaked)
@fastapi_app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "system": "NuxBill SaaS",
        "mode": "Hybrid",
        "version": "2.0.0",
    }


# 4. Mount Flask App
# Everything NOT matched by FastAPI routes falls through to Flask
fastapi_app.mount("/", WSGIMiddleware(flask_app))

# For running with: uvicorn app.asgi:fastapi_app --reload
