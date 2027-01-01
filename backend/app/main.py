import logging
import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.admin import router as admin_router
from app.api.admin_merchant_refunds import router as admin_merchant_refunds_router
from app.api.auth import router as auth_router
from app.api.beneficiaries import router as beneficiaries_router
from app.api.compliance import router as compliance_router
from app.api.crm import router as crm_router
from app.api.ledger import router as ledger_router
from app.api.merchant_balance import router as merchant_balance_router
from app.api.merchant_checkout import router as merchant_checkout_router
from app.api.merchant_refunds import router as merchant_refunds_router
from app.api.merchants import router as merchants_router
from app.api.payments import router as payments_router
from app.api.transfers import router as transfers_router
from app.api.wallet_transfers import router as wallet_transfers_router
from app.config import get_settings
from app.database import (
    check_database_connection,
    close_database,
)
from app.rate_limiting import AuthenticationRateLimitMiddleware

# =========================================================

# CONFIGURATION
# =========================================================

settings = get_settings()

APP_NAME = settings.APP_NAME
APP_VERSION = settings.API_VERSION
API_PREFIX = settings.API_PREFIX.rstrip("/")

APP_ENV = settings.APP_ENV
IS_PRODUCTION = APP_ENV == "production"

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    ),
)

logger = logging.getLogger("remit")


# =========================================================
# APPLICATION LIFECYCLE
# =========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting %s API", APP_NAME)

    app.state.started_at = time.time()

    redis_client = None
    if settings.REDIS_URL is not None:
        try:
            redis_client = Redis.from_url(
                settings.REDIS_URL.get_secret_value(),
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=3,
                socket_timeout=3,
                health_check_interval=30,
            )
            await redis_client.ping()
            app.state.rate_limit_redis = redis_client
            logger.info("Redis authentication rate-limit store connected.")
        except Exception:
            logger.exception("Redis authentication rate-limit store unavailable.")
            if redis_client is not None:
                await redis_client.aclose()
            redis_client = None
            app.state.rate_limit_redis = None
    else:
        app.state.rate_limit_redis = None
        if IS_PRODUCTION:
            logger.error("REDIS_URL is not configured; authentication endpoints will fail closed.")

    try:
        database_available = await check_database_connection()

        if not database_available:
            raise RuntimeError(
                "Remit startup failed: PostgreSQL is unavailable."
            )

        logger.info("PostgreSQL connection established.")

        yield

    except Exception:
        logger.exception("Application lifecycle error.")
        raise

    finally:
        logger.info("Shutting down %s API", APP_NAME)

        try:
            await close_database()
            logger.info("Database connections closed.")

        except Exception:
            logger.exception(
                "Failed to close database connections."
            )

        if redis_client is not None:
            try:
                await redis_client.aclose()
            except Exception:
                logger.exception("Failed to close Redis connection.")


# =========================================================
# FASTAPI APPLICATION
# =========================================================

app = FastAPI(
    title=APP_NAME,
    description=(
        "Remit - International money transfer "
        "and remittance platform."
    ),
    version=APP_VERSION,
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
    lifespan=lifespan,
)


# =========================================================
# REQUEST ID MIDDLEWARE
# =========================================================

class RequestIDMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        supplied_id = request.headers.get("X-Request-ID")

        # Only accept simple, bounded request identifiers.
        if (
            supplied_id
            and len(supplied_id) <= 64
            and re.fullmatch(r"[A-Za-z0-9._-]+", supplied_id)
        ):
            request_id = supplied_id
        else:
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        response = await call_next(request)

        response.headers["X-Request-ID"] = request_id

        return response


app.add_middleware(RequestIDMiddleware)


# =========================================================
# SECURITY HEADERS
# =========================================================

class SecurityHeadersMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        response = await call_next(request)

        response.headers["X-Content-Type-Options"] = "nosniff"

        response.headers["X-Frame-Options"] = "DENY"

        response.headers["Referrer-Policy"] = (
            "strict-origin-when-cross-origin"
        )

        response.headers["Cache-Control"] = "no-store"

        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )

        if IS_PRODUCTION:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        return response


app.add_middleware(SecurityHeadersMiddleware)


# =========================================================
# CORS CONFIGURATION
# =========================================================

cors_origins = settings.cors_origins_list

if IS_PRODUCTION:

    if not cors_origins or "*" in cors_origins:
        raise RuntimeError(
            "Production requires explicit CORS origins."
        )

    if any(
        "localhost" in origin or "127.0.0.1" in origin
        for origin in cors_origins
    ):
        raise RuntimeError(
            "Localhost origins are not permitted in production."
        )


app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "X-Request-ID",
        "Idempotency-Key",
    ],
    expose_headers=[
        "X-Request-ID",
    ],
    max_age=600,
)

app.add_middleware(
    AuthenticationRateLimitMiddleware,
    production=IS_PRODUCTION,
)


# =========================================================
# GLOBAL EXCEPTION HANDLER
# =========================================================

@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:

    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    logger.exception(
        "Unhandled application exception. Request ID: %s",
        request_id,
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": (
                    "An unexpected error occurred. "
                    "Please try again later."
                ),
            },
            "request_id": request_id,
        },
    )


# =========================================================
# ROOT ENDPOINT
# =========================================================

@app.get("/", tags=["System"])
async def root():

    return {
        "success": True,
        "application": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "message": "Remit API is running.",
    }


# =========================================================
# LIVENESS CHECK
# =========================================================

@app.get("/health", tags=["System"])
async def health_check():

    return {
        "success": True,
        "status": "alive",
        "application": APP_NAME,
    }


# =========================================================
# DATABASE READINESS CHECK
# =========================================================

@app.get("/health/ready", tags=["System"])
async def readiness_check():

    database_ok = await check_database_connection()

    if not database_ok:
        return JSONResponse(
            status_code=503,
            content={
                "success": False,
                "status": "not_ready",
                "database": "unavailable",
            },
        )

    return {
        "success": True,
        "status": "ready",
        "database": "connected",
    }


# =========================================================
# SYSTEM STATUS
# =========================================================

@app.get(
    f"{API_PREFIX}/system/status",
    tags=["System"],
)
async def system_status():

    database_ok = await check_database_connection()

    uptime = time.time() - getattr(
        app.state,
        "started_at",
        time.time(),
    )

    return {
        "success": database_ok,
        "application": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
        "status": (
            "operational"
            if database_ok
            else "degraded"
        ),
        "database": (
            "connected"
            if database_ok
            else "unavailable"
        ),
        "uptime_seconds": round(uptime, 2),
    }


# =========================================================
# API ROUTERS
# =========================================================

app.include_router(auth_router)

app.include_router(admin_router)

app.include_router(admin_merchant_refunds_router)

app.include_router(crm_router)

app.include_router(beneficiaries_router)

app.include_router(compliance_router)

app.include_router(ledger_router)

app.include_router(merchants_router)

app.include_router(merchant_checkout_router, prefix=API_PREFIX)

app.include_router(merchant_balance_router, prefix=API_PREFIX)

app.include_router(merchant_refunds_router, prefix=API_PREFIX)

app.include_router(payments_router)

app.include_router(transfers_router)

app.include_router(wallet_transfers_router)


# =========================================================
# END
# =========================================================
