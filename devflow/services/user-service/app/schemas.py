import re
from datetime import datetime

from pydantic import BaseModel, field_validator


class UserCreate(BaseModel):
    email: str
    username: str
    full_name: str | None = None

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
