"""Rate limiting.

Global 120/min/IP middleware (health-exempt) + slowapi decorator limits on
credential endpoints (login/register: 10/min). Key: first X-Forwarded-For
hop when present (ALB sets it), else peer IP. WARNING: trusting
X-Forwarded-For is only safe behind a proxy that strips client-supplied
headers (ALB does); on a directly exposed port a client could spoof it to
rotate keys -- acceptable for this deployment shape, documented in
docs/owasp-checklist.md.

slowapi's SlowAPIMiddleware is intentionally NOT used for the global limit:
it cannot find handlers inside FastAPI 0.168's _IncludedRouter and silently
exempts those routes (verified; see AUDIT.md). The middleware below counts
explicitly instead.
"""

from __future__ import annotations

import threading
import time

from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware

from .database import settings


def client_key(request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return get_remote_address(request)


limiter = Limiter(
    key_func=client_key,
    default_limits=["120/minute"],
    enabled=settings.RATE_LIMIT_ENABLED,
)

GLOBAL_LIMIT_PER_MINUTE = 120
_EXEMPT_PREFIXES = ("/health", "/docs", "/redoc", "/openapi.json")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Fixed-window per-key counter. Health probes exempt (ALB/ECS frequent)."""

    def __init__(self, app):
        super().__init__(app)
        self._lock = threading.Lock()
        self._hits: dict[str, tuple[float, int]] = {}

    async def dispatch(self, request, call_next):
        if not limiter.enabled or request.url.path.startswith(_EXEMPT_PREFIXES):
            return await call_next(request)
        key = client_key(request)
        now = time.time()
        with self._lock:
            start, count = self._hits.get(key, (now, 0))
            if now - start >= 60:
                start, count = now, 0
            count += 1
            self._hits[key] = (start, count)
        if count > GLOBAL_LIMIT_PER_MINUTE:
            retry_after = max(1, int(60 - (now - start)))
            return JSONResponse(
                {"detail": "Too many requests"},
                status_code=429,
                headers={"Retry-After": str(retry_after)},
            )
        return await call_next(request)
