from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    ApiResponse,
    LoginRequest,
    RefreshTokenRequest,
    SignupRequest,
    TokenResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication Manager"])


@router.post(
    "/signup",
    response_model=ApiResponse[TokenResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    description="Creates a new user profile with ROLE_USER permissions and returns tokens.",
)
def signup(request: SignupRequest, db: Session = Depends(get_db)):
    token_response = AuthService.register_user(db, request)
    return ApiResponse.ok(token_response, "User registered successfully.")


@router.post(
    "/login",
    response_model=ApiResponse[TokenResponse],
    summary="Authenticate user credentials",
    description="Authenticates credentials and returns a short-lived access token along with a refresh token.",
)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    token_response = AuthService.authenticate_user(db, request)
    return ApiResponse.ok(token_response, "Login successful.")


@router.post(
    "/refresh",
    response_model=ApiResponse[TokenResponse],
    summary="Refresh expired access token",
    description="Acquires a fresh short-lived JWT Access Token using an active session Refresh Token.",
)
def refresh(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    token_response = AuthService.refresh_access_token(db, request)
    return ApiResponse.ok(token_response, "Access token refreshed successfully.")
