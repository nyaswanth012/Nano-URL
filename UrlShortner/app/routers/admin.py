from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import (
    ApiResponse,
    PageResponse,
    PlatformAnalyticsResponse,
    UserResponse,
)
from app.security import require_admin
from app.services.admin_service import AdminService

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Admin Console"],
    dependencies=[Depends(require_admin)],
)


@router.get(
    "/users",
    response_model=ApiResponse[PageResponse[UserResponse]],
    summary="List all registered users",
    description="Retrieves a paginated list of all users registered on the platform.",
)
def list_users(
    page: int = Query(0, ge=0),
    size: int = Query(10, ge=1, le=100),
    sortBy: str = Query("createdAt"),
    direction: str = Query("DESC"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    response = AdminService.list_all_users(
        db, page=page, size=size, sort_by=sortBy, direction=direction
    )
    return ApiResponse.ok(response)


@router.put(
    "/users/{user_id}/block",
    response_model=ApiResponse[None],
    summary="Block a user account",
    description="Suspends a user account, terminating their ability to log in or refresh tokens.",
)
def block_user(user_id: int, db: Session = Depends(get_db)):
    AdminService.block_user(db, user_id)
    return ApiResponse.ok(None, "User account blocked successfully.")


@router.put(
    "/users/{user_id}/unblock",
    response_model=ApiResponse[None],
    summary="Unblock a user account",
    description="Re-activates a suspended user account.",
)
def unblock_user(user_id: int, db: Session = Depends(get_db)):
    AdminService.unblock_user(db, user_id)
    return ApiResponse.ok(None, "User account unblocked successfully.")


@router.delete(
    "/urls/{url_id}",
    response_model=ApiResponse[None],
    summary="Delete any short URL mapping",
    description="Administrative override permitting permanent deletion of any short code on the platform.",
)
def delete_url(url_id: int, db: Session = Depends(get_db)):
    AdminService.delete_any_url(db, url_id)
    return ApiResponse.ok(None, "URL deleted successfully.")


@router.get(
    "/analytics",
    response_model=ApiResponse[PlatformAnalyticsResponse],
    summary="Get global platform analytics",
    description="Gathers total metrics and client browser/OS/device distributions for system monitoring.",
)
def get_platform_analytics(db: Session = Depends(get_db)):
    response = AdminService.get_platform_analytics(db)
    return ApiResponse.ok(response)
