import logging
import os

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from .database import get_db, engine, settings
from . import models
from .routes import router

# ── Structured JSON logging (CloudWatch parses this automatically) ───────────
logging.basicConfig(
    level=settings.LOG_LEVEL.upper(),
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)
logger = logging.getLogger("user-service")

# Create all tables on first startup (use Alembic for migrations in production)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="User Service",
    description="Manages user accounts for the DevFlow platform.",
    version="1.0.0",
    # Disable interactive docs in production to reduce attack surface
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1/users", tags=["users"])


@app.get("/health", include_in_schema=False)
def health_check(db: Session = Depends(get_db)):
    """
    Called by ECS task health check AND the ALB target group every 30 s.
    If this returns non-200, ECS stops routing traffic to this task and
    the circuit breaker may trigger a rollback.
    """
    try:
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "service": "user-service", "db": "connected"}
    except Exception as exc:
        logger.error("DB health check failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )


@app.get("/", include_in_schema=False)
def root():
    return {"service": "user-service", "version": "1.0.0", "env": settings.ENVIRONMENT}


@app.on_event("startup")
async def on_startup():
    logger.info("User service starting", extra={"env": settings.ENVIRONMENT})


@app.on_event("shutdown")
async def on_shutdown():
    logger.info("User service shutting down — draining connections")
