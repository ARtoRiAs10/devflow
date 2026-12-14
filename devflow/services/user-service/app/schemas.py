import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class UserCreate(BaseModel):
    email: str
    username: str
    full_name: str | None = None
    # Optional at the schema level so pre-auth clients keep working;
    # accounts intended to log in must set one (>= 8 chars, hashed, never stored raw).
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("password", mode="before")
    @classmethod
    def _empty_password_is_unset(cls, v):
        # Forms submit "" for "no password" -- treat as unset, not a 422.
        return v or None

    @field_validator("username")
    @classmethod
    def username_valid(cls, v: str) -> str:
        # NOTE: the previous check stripped _/- then tested isalnum(), which
        # let spaces through ("a b" cleaned to "ab"). Anchor the raw value.
        if not re.fullmatch(r"[A-Za-z0-9_-]+", v):
            raise ValueError("Username may only contain letters, digits, _ and -")
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        return v.lower()

    @field_validator("email")
    @classmethod
    def email_valid(cls, v: str) -> str:
        v = v.lower().strip()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", v):
            raise ValueError("Invalid email address")
        return v


class UserUpdate(BaseModel):
    full_name: str | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    full_name: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserList(BaseModel):
    users: list[UserResponse]
    total: int
    skip: int
    limit: int


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth2 token type, not a secret
    expires_in_minutes: int = 30
