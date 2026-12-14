"""Product Service — Manages the product catalogue for the DevFlow platform."""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

from . import models
from .database import engine, get_db, settings
from .ratelimit import RateLimitMiddleware, limiter
from .routes import router

# ── Structured JSON logging (CloudWatch parses this automatically) ───────────
logging.basicConfig(
    level=settings.LOG_LEVEL.upper(),
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("product-service")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Product Service starting", extra={"env": settings.ENVIRONMENT})
    if not settings.JWT_SECRET:
        logger.warning("JWT_SECRET unset: authentication DISABLED (dev mode only)")
    if settings.CREATE_TABLES_ON_STARTUP:
        # Table creation used to run at import time, which crashed the whole
        # process (and test collection) whenever the DB was briefly
        # unreachable. At startup we log and continue: /health returns 503
        # until the DB is reachable, so the ALB/ECS health checks keep the
        # task out of rotation instead of crash-looping on import.
        try:
            models.Base.metadata.create_all(bind=engine)
        except Exception as exc:  # noqa: BLE001 - logged; health endpoint reports it
            logger.error("create_all failed (DB unavailable?): %s", exc)
    yield
    logger.info("Product Service shutting down — draining connections")


app = FastAPI(
    title="Product Service",
    description="Manages the product catalogue for the DevFlow platform.",
    version="1.0.0",
    lifespan=lifespan,
    # Disable interactive docs in production to reduce attack surface
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url=None,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(RateLimitMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)

app.include_router(router, prefix="/api/v1/products", tags=["products"])


@app.get("/health", include_in_schema=False)
def health_check(db: Session = Depends(get_db)):
    """ECS task health check AND ALB target-group check (every 30 s).

    Non-200 stops routing to this task and can trigger ECS rollback.
    """
    try:
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "service": "product-service", "db": "connected"}
    except Exception as exc:
        logger.error("DB health check failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc


@app.get("/", include_in_schema=False)
def root():
    return {"service": "product-service", "version": "1.0.0", "env": settings.ENVIRONMENT}
