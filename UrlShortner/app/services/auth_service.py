from sqlalchemy.orm import Session

from app.exceptions import ConflictException, UnauthorizedException
from app.models import Role, RoleName, User
from app.schemas import LoginRequest, RefreshTokenRequest, SignupRequest, TokenResponse
from app.security import create_access_token, hash_password, verify_password
from app.services.refresh_token_service import RefreshTokenService


class AuthService:
    """Handles user signup, login, and JWT access token refresh."""

    @staticmethod
    def _ensure_role(db: Session, role_name: RoleName) -> Role:
        role = db.query(Role).filter(Role.name == role_name).first()
        if role is None:
            role = Role(name=role_name)
            db.add(role)
            db.commit()
            db.refresh(role)
        return role

    @classmethod
    def register_user(cls, db: Session, request: SignupRequest) -> TokenResponse:
        existing = db.query(User).filter(User.email == request.email).first()
        if existing is not None:
            raise ConflictException("Email address is already in use.")

        user_role = cls._ensure_role(db, RoleName.ROLE_USER)
        cls._ensure_role(db, RoleName.ROLE_ADMIN)

        user = User(
            email=request.email,
            password=hash_password(request.password),
            is_blocked=False,
            roles=[user_role],
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        roles = [role.name.value for role in user.roles]
        access_token = create_access_token(user.email, roles)
        refresh_token = RefreshTokenService.create_refresh_token(db, user.id)

        return TokenResponse(
            accessToken=access_token,
            refreshToken=refresh_token.token,
            email=user.email,
            roles=roles,
        )

    @classmethod
    def authenticate_user(cls, db: Session, request: LoginRequest) -> TokenResponse:
        user = db.query(User).filter(User.email == request.email).first()
        if user is None or not verify_password(request.password, user.password):
            raise UnauthorizedException("Authentication failed: Invalid email or password.")

        if user.is_blocked:
            raise UnauthorizedException("Your account is blocked. Please contact system support.")

        roles = [role.name.value for role in user.roles]
        access_token = create_access_token(user.email, roles)
        refresh_token = RefreshTokenService.create_refresh_token(db, user.id)

        return TokenResponse(
            accessToken=access_token,
            refreshToken=refresh_token.token,
            email=user.email,
            roles=roles,
        )

    @classmethod
    def refresh_access_token(cls, db: Session, request: RefreshTokenRequest) -> TokenResponse:
        refresh_token = RefreshTokenService.find_by_token(db, request.refreshToken)
        if refresh_token is None:
            raise UnauthorizedException("Invalid refresh token. Please sign in again.")

        RefreshTokenService.verify_expiration(db, refresh_token)
        user = refresh_token.user

        if user.is_blocked:
            raise UnauthorizedException("Your account is blocked. Please contact system support.")

        roles = [role.name.value for role in user.roles]
        new_access_token = create_access_token(user.email, roles)

        return TokenResponse(
            accessToken=new_access_token,
            refreshToken=request.refreshToken,
            email=user.email,
            roles=roles,
        )
