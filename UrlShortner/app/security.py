import base64
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Union

import bcrypt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.exceptions import ForbiddenException, UnauthorizedException
from app.models import RoleName, User

logger = logging.getLogger(__name__)
settings = get_settings()

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    """Hash a password using bcrypt (salted automatically)."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def _get_signing_key() -> Union[bytes, str]:
    """
    Decode Base64-encoded JWT secret for HMAC-SHA256 signing.
    Falls back to raw UTF-8 secret string if not valid Base64.
    """
    secret = settings.jwt_secret
    try:
        decoded = base64.b64decode(secret, validate=True)
        if len(decoded) >= 16:
            return decoded
    except Exception:
        pass
    return secret


def create_access_token(email: str, roles: List[str]) -> str:
    """Generate a short-lived signed HS256 JWT access token."""
    now = datetime.now(timezone.utc)
    expires = now + timedelta(milliseconds=settings.jwt_expiration_ms)
    payload = {
        "sub": email,
        "roles": roles,
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
    }
    return jwt.encode(payload, _get_signing_key(), algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Verify and decode a JWT access token."""
    return jwt.decode(
        token,
        _get_signing_key(),
        algorithms=[settings.jwt_algorithm],
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate request via Bearer JWT and reject missing/invalid/blocked users."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise UnauthorizedException("Authentication is required to access this resource.")

    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        email = payload.get("sub")
        if not email:
            raise UnauthorizedException("Authentication is required to access this resource.")
    except JWTError as exc:
        logger.warning("JWT validation failed: %s", exc)
        raise UnauthorizedException("Invalid or expired JWT token.") from exc

    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise UnauthorizedException("Authentication is required to access this resource.")

    if user.is_blocked:
        logger.warning("Blocked user '%s' attempted to access authenticated route.", email)
        raise UnauthorizedException("Your account is blocked. Please contact system support.")

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Enforce ROLE_ADMIN authorization for administrative endpoints."""
    is_admin = any(role.name == RoleName.ROLE_ADMIN for role in current_user.roles)
    if not is_admin:
        raise ForbiddenException("You do not have permission to access this resource.")
    return current_user
