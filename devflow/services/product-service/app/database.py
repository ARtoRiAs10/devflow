"""Database engine/session factory and settings.

Settings are validated by pydantic-settings; invalid env (e.g. a malformed
DATABASE_URL) fails fast at startup. Engine pool arguments are only passed
to PostgreSQL — passing pool_size/max_overflow to SQLite's dialect raises
in SQLAlchemy 2.x, which previously made the test suite import fail
whenever DATABASE_URL pointed at SQLite.
"""

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "postgresql+psycopg2://devflow:devflow_local@localhost:5432/devflow"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "info"
    # Comma-separated browser origins allowed by CORS. Defaults to the local
    # dev frontends only -- never "*" (the previous default allowed any site
    # to call these authenticated-by-nothing CRUD APIs).
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    # Dev convenience only. In production, manage schema with Alembic
    # migrations instead (see AUDIT.md follow-ups) and set this to false.
    CREATE_TABLES_ON_STARTUP: bool = True
    # Empty = auth disabled (dev only). Production refuses to start without
    # a long secret -- see _require_secret_in_production below.
    JWT_SECRET: str = ""
    RATE_LIMIT_ENABLED: bool = True
    PORT: int = 8001

    @model_validator(mode="after")
    def _require_secret_in_production(self):
        if self.ENVIRONMENT == "production" and len(self.JWT_SECRET) < 32:
            raise ValueError("JWT_SECRET must be set (>=32 chars) when ENVIRONMENT=production")
        return self

    def allowed_origins(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


settings = Settings()


class Base(DeclarativeBase):
    pass


def _make_engine(url: str):
    # SQLAlchemy >= 2.1 maps bare postgresql:// to the psycopg (v3) driver.
    # Existing DATABASE_URL values (compose, ECS Secrets Manager) use
    # psycopg2, so normalise instead of breaking every deployed env.
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(
        url,
        pool_pre_ping=True,  # reconnect on stale connections
        pool_size=5,
        max_overflow=10,
        pool_recycle=300,
    )


engine = _make_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency — yields a DB session and guarantees cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
