"""User Service — Manages user accounts for the DevFlow platform."""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text
from sqlalchemy.orm import Session

from . import models
from .auth import _DUMMY_HASH, create_access_token, get_current_user_id, verify_password
from .database import engine, get_db, settings
from .ratelimit import RateLimitMiddleware, limiter
from .routes import router
from .schemas import LoginRequest, TokenResponse, UserResponse

# ── Structured JSON logging (CloudWatch parses this automatically) ───────────
logging.basicConfig(
    level=settings.LOG_LEVEL.upper(),
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("user-service")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("User Service starting", extra={"env": settings.ENVIRONMENT})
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
    logger.info("User Service shutting down — draining connections")


app = FastAPI(
    title="User Service",
    description="Manages user accounts for the DevFlow platform.",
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
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)

app.include_router(router, prefix="/api/v1/users", tags=["users"])


@app.get("/health", include_in_schema=False)
def health_check(db: Session = Depends(get_db)):
    """ECS task health check AND ALB target-group check (every 30 s).

    Non-200 stops routing to this task and can trigger ECS rollback.
    """
    try:
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "service": "user-service", "db": "connected"}
    except Exception as exc:
        logger.error("DB health check failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc


# ── Auth endpoints ───────────────────────────────────────────────────────────
@app.post("/api/v1/auth/login", response_model=TokenResponse, tags=["auth"])
@limiter.limit("10/minute")
async def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):
    """Exchange username+password for a 30-minute bearer token (10/min/IP)."""
    user = db.query(models.User).filter(models.User.username == payload.username.lower()).first()
    # One PBKDF2 round either way (timing-oracle mitigation), one generic error.
    ok = verify_password(
        payload.password,
        user.password_hash if (user and user.password_hash) else _DUMMY_HASH,
    )
    if not user or not user.password_hash or not ok or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenResponse(
        access_token=create_access_token(user.id, user.username),
        expires_in_minutes=30,
    )


@app.get("/api/v1/auth/me", response_model=UserResponse, tags=["auth"])
def me(user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)):
    user = db.get(models.User, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user


@app.get("/", include_in_schema=False)
def root():
    return {"service": "user-service", "version": "1.0.0", "env": settings.ENVIRONMENT}
