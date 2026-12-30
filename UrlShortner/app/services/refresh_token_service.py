import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.exceptions import ResourceNotFoundException, UnauthorizedException
from app.models import RefreshToken, User

settings = get_settings()


class RefreshTokenService:
    """Manages session refresh tokens with single-active-session rotation."""

    @staticmethod
    def find_by_token(db: Session, token: str) -> Optional[RefreshToken]:
        return db.query(RefreshToken).filter(RefreshToken.token == token).first()

    @staticmethod
    def create_refresh_token(db: Session, user_id: int) -> RefreshToken:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            raise ResourceNotFoundException(f"User not found with id: {user_id}")

        # Remove older token for this user (token rotation / session hygiene)
        db.query(RefreshToken).filter(RefreshToken.user_id == user_id).delete()
        db.flush()

        expiry = datetime.now(timezone.utc) + timedelta(
            milliseconds=settings.jwt_refresh_expiration_ms
        )
        refresh_token = RefreshToken(
            token=str(uuid.uuid4()),
            expiry_date=expiry,
            user_id=user.id,
        )
        db.add(refresh_token)
        db.commit()
        db.refresh(refresh_token)
        return refresh_token

    @staticmethod
    def verify_expiration(db: Session, token: RefreshToken) -> RefreshToken:
        expiry = token.expiry_date
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        if expiry < datetime.now(timezone.utc):
            db.delete(token)
            db.commit()
            raise UnauthorizedException("Refresh token has expired. Please sign in again.")
        return token

    @staticmethod
    def delete_by_user_id(db: Session, user_id: int) -> int:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            raise ResourceNotFoundException(f"User not found with id: {user_id}")
        deleted = db.query(RefreshToken).filter(RefreshToken.user_id == user_id).delete()
        db.commit()
        return deleted
