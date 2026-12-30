import re
from datetime import datetime, timezone
from typing import Dict, Generic, List, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

T = TypeVar("T")

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
URL_REGEX = re.compile(
    r"^(https?|ftp|file)://[-a-zA-Z0-9+&@#/%?=~_|!:,.;]*[-a-zA-Z0-9+&@#/%=~_|]$"
)
ALIAS_REGEX = re.compile(r"^[a-zA-Z0-9\-_]*$")


def _serialize_utc(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ApiResponse(BaseModel, Generic[T]):
    """Standard success response envelope."""

    success: bool = True
    message: str = "Operation completed successfully"
    data: Optional[T] = None
    timestamp: datetime = Field(default_factory=utc_now)

    @field_serializer("timestamp")
    def serialize_timestamp(self, value: datetime) -> str:
        return _serialize_utc(value)  # type: ignore[return-value]

    @classmethod
    def ok(cls, data: Optional[T] = None, message: str = "Operation completed successfully"):
        return cls(success=True, message=message, data=data, timestamp=utc_now())


class PageResponse(BaseModel, Generic[T]):
    """Standard pagination response envelope."""

    content: List[T]
    pageNumber: int
    pageSize: int
    totalElements: int
    totalPages: int
    isLast: bool


class SignupRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned:
            raise ValueError("Email must not be blank")
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError("Email must be a valid email address")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Password must not be blank")
        if not (6 <= len(value) <= 50):
            raise ValueError("Password must be between 6 and 50 characters")
        return value


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned:
            raise ValueError("Email must not be blank")
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError("Email must be a valid email address")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Password must not be blank")
        return value


class RefreshTokenRequest(BaseModel):
    refreshToken: str

    @field_validator("refreshToken")
    @classmethod
    def validate_token(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Refresh token must not be blank")
        return value.strip()


class TokenResponse(BaseModel):
    accessToken: str
    refreshToken: str
    email: str
    roles: List[str]


class UrlRequest(BaseModel):
    longUrl: str
    customAlias: Optional[str] = None
    expirationDate: Optional[datetime] = None

    @field_validator("longUrl")
    @classmethod
    def validate_long_url(cls, value: str) -> str:
        cleaned = value.strip() if value else ""
        if not cleaned:
            raise ValueError("Long URL must not be blank")
        if len(cleaned) > 2048:
            raise ValueError("Long URL length cannot exceed 2048 characters")
        if not URL_REGEX.match(cleaned):
            raise ValueError("Invalid long URL format")
        return cleaned

    @field_validator("customAlias")
    @classmethod
    def validate_custom_alias(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not (3 <= len(cleaned) <= 50):
            raise ValueError("Custom alias must be between 3 and 50 characters")
        if not ALIAS_REGEX.match(cleaned):
            raise ValueError(
                "Custom alias can only contain alphanumeric characters, hyphens, and underscores"
            )
        return cleaned

    @field_validator("expirationDate")
    @classmethod
    def validate_expiration_date(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None
        dt = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
        if dt <= datetime.now(timezone.utc):
            raise ValueError("Expiration date must be in the future")
        return dt


class UrlResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    longUrl: str
    shortUrl: str
    shortCode: str
    clicks: int
    createdAt: datetime
    expirationDate: Optional[datetime] = None
    lastAccessed: Optional[datetime] = None

    @field_serializer("createdAt", "expirationDate", "lastAccessed")
    def serialize_dates(self, value: Optional[datetime]) -> Optional[str]:
        return _serialize_utc(value)


class UserResponse(BaseModel):
    id: int
    email: str
    isBlocked: bool
    roles: List[str]
    createdAt: datetime

    @field_serializer("createdAt")
    def serialize_created_at(self, value: datetime) -> str:
        return _serialize_utc(value)  # type: ignore[return-value]


class PlatformAnalyticsResponse(BaseModel):
    totalUrls: int
    totalClicks: int
    totalUsers: int
    browserDistribution: Dict[str, int]
    osDistribution: Dict[str, int]
    deviceDistribution: Dict[str, int]
