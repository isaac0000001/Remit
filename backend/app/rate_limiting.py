import hashlib
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("remit.security.rate_limit")

# Atomic fixed-window increment. The first request establishes the expiry.
_INCREMENT_WITH_TTL = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return count
"""

_AUTH_POLICIES: dict[str, tuple[int, int]] = {
    # path: (maximum requests per client IP, window seconds)
    "/auth/login": (10, 900),
    "/admin/login": (5, 900),
    "/auth/register": (5, 3600),
}


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _request_identity(request: Request) -> str:
    # Do not trust X-Forwarded-For here: it is client-controlled unless the
    # deployment explicitly configures trusted proxy handling.
    return request.client.host if request.client else "unknown"


class AuthenticationRateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-backed distributed throttling for public authentication routes."""

    def __init__(self, app: Any, *, production: bool) -> None:
        super().__init__(app)
        self.production = production

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Any]],
    ):
        policy = _AUTH_POLICIES.get(request.url.path)
        if request.method != "POST" or policy is None:
            return await call_next(request)

        redis = getattr(request.app.state, "rate_limit_redis", None)
        if redis is None:
            if self.production:
                logger.error("Authentication rate limiting is unavailable.")
                return JSONResponse(
                    status_code=503,
                    content={"detail": "Authentication is temporarily unavailable."},
                    headers={"Retry-After": "30", "Cache-Control": "no-store"},
                )
            return await call_next(request)

        maximum, window = policy
        identity = _request_identity(request)
        key = f"remit:ratelimit:{request.url.path}:ip:{_digest(identity)}"

        try:
            count = int(await redis.eval(_INCREMENT_WITH_TTL, 1, key, window))
            if count > maximum:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many authentication attempts. Please try again later."},
                    headers={
                        "Retry-After": str(window),
                        "Cache-Control": "no-store",
                    },
                )
        except RedisError:
            logger.exception("Authentication rate-limit store is unavailable.")
            if self.production:
                return JSONResponse(
                    status_code=503,
                    content={"detail": "Authentication is temporarily unavailable."},
                    headers={"Retry-After": "30", "Cache-Control": "no-store"},
                )

        return await call_next(request)
