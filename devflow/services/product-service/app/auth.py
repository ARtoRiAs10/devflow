"""Authentication: PBKDF2 password hashing + JWT bearer tokens.

Design (deliberate, dependency-light):
- Passwords: PBKDF2-HMAC-SHA256 (stdlib `hashlib`), per-user random salt,
  600k iterations (OWASP recommendation), constant-time verification.
  Stored as `pbkdf2_sha256$iterations$salt_b64$hash_b64` in users.password_hash.
- Tokens: short-lived HS256 JWTs (30 min) signed with JWT_SECRET.
  Verification is stateless (signature + expiry + subject shape) so all
  services sharing JWT_SECRET can validate each other's tokens.
- Enforcement: if JWT_SECRET is unset AND ENVIRONMENT != production, the
  API runs open for local development (loud warning at startup). In
  production the app refuses to start without a >=32-char secret
  (see Settings model validator in database.py).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .database import settings

ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30
_PBKDF2_ITERATIONS = 600_000
bearer_scheme = HTTPBearer(auto_error=False)

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not authenticated",
    headers={"WWW-Authenticate": "Bearer"},
)


# ── Passwords ────────────────────────────────────────────────────────────────
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ITERATIONS)
    return (
        f"pbkdf2_sha256${_PBKDF2_ITERATIONS}"
        f"${base64.b64encode(salt).decode()}"
        f"${base64.b64encode(digest).decode()}"
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt_b64, digest_b64 = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), base64.b64decode(salt_b64), int(iterations)
        )
    except Exception:  # noqa: BLE001 - malformed stored hash == no match
        return False
    return hmac.compare_digest(candidate, base64.b64decode(digest_b64))


# Unknown-user logins still pay one PBKDF2 round so response timing does not
# reveal whether the username exists.
_DUMMY_HASH = hash_password("dummy-password-for-timing")


# ── JWT ──────────────────────────────────────────────────────────────────────
def create_access_token(user_id: int, username: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "username": username,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.JWT_SECRET, algorithms=[ALGORITHM])


async def get_current_user_id(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> int | None:
    """Gate for protected endpoints.

    Returns the authenticated user id, or None in unauthenticated dev mode
    (no JWT_SECRET outside production). Raises 401 otherwise.
    """
    if not settings.JWT_SECRET:
        if settings.ENVIRONMENT == "production":  # defense in depth (validator also blocks)
            raise HTTPException(status_code=503, detail="Authentication not configured")
        return None
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _UNAUTHORIZED
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise _UNAUTHORIZED from None
    subject = payload.get("sub", "")
    if not str(subject).isdigit():
        raise _UNAUTHORIZED
    return int(subject)


def require_auth():  # noqa: D103 - small helper for route dependencies
    return Depends(get_current_user_id)
