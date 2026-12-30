import math
from typing import Dict

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.exceptions import BadRequestException, ResourceNotFoundException
from app.models import Analytics, RoleName, Url, User
from app.schemas import PageResponse, PlatformAnalyticsResponse, UserResponse

USER_SORT_FIELDS = {
    "id": User.id,
    "email": User.email,
    "createdAt": User.created_at,
    "updatedAt": User.updated_at,
    "isBlocked": User.is_blocked,
}


class AdminService:
    """Administrative dashboard operations and platform-wide analytics."""

    @staticmethod
    def _map_to_user_response(user: User) -> UserResponse:
        return UserResponse(
            id=user.id,
            email=user.email,
            isBlocked=user.is_blocked,
            roles=[role.name.value for role in user.roles],
            createdAt=user.created_at,
        )

    @classmethod
    def list_all_users(
        cls,
        db: Session,
        page: int = 0,
        size: int = 10,
        sort_by: str = "createdAt",
        direction: str = "DESC",
    ) -> PageResponse[UserResponse]:
        page = max(0, page)
        size = max(1, min(size, 100))
        column = USER_SORT_FIELDS.get(sort_by, User.created_at)
        order = column.asc() if direction.upper() == "ASC" else column.desc()

        query = db.query(User).order_by(order)
        total_elements = query.count()
        total_pages = math.ceil(total_elements / size) if total_elements > 0 else 0
        users = query.offset(page * size).limit(size).all()
        content = [cls._map_to_user_response(user) for user in users]
        is_last = (page + 1) >= total_pages if total_pages > 0 else True

        return PageResponse(
            content=content,
            pageNumber=page,
            pageSize=size,
            totalElements=total_elements,
            totalPages=total_pages,
            isLast=is_last,
        )

    @staticmethod
    def block_user(db: Session, user_id: int) -> None:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            raise ResourceNotFoundException(f"User not found with id: {user_id}")

        is_admin = any(role.name == RoleName.ROLE_ADMIN for role in user.roles)
        if is_admin:
            raise BadRequestException("Administrator accounts cannot be blocked.")

        user.is_blocked = True
        db.commit()

    @staticmethod
    def unblock_user(db: Session, user_id: int) -> None:
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            raise ResourceNotFoundException(f"User not found with id: {user_id}")

        user.is_blocked = False
        db.commit()

    @staticmethod
    def delete_any_url(db: Session, url_id: int) -> None:
        url = db.query(Url).filter(Url.id == url_id).first()
        if url is None:
            raise ResourceNotFoundException(f"URL not found with id: {url_id}")
        db.delete(url)
        db.commit()

    @staticmethod
    def _distribution(db: Session, column) -> Dict[str, int]:
        rows = db.query(column, func.count(Analytics.id)).group_by(column).all()
        return {(key if key is not None else "Unknown"): int(count) for key, count in rows}

    @classmethod
    def get_platform_analytics(cls, db: Session) -> PlatformAnalyticsResponse:
        total_users = int(db.query(func.count(User.id)).scalar() or 0)
        total_urls = int(db.query(func.count(Url.id)).scalar() or 0)
        total_clicks = int(db.query(func.coalesce(func.sum(Url.clicks), 0)).scalar() or 0)

        return PlatformAnalyticsResponse(
            totalUrls=total_urls,
            totalClicks=total_clicks,
            totalUsers=total_users,
            browserDistribution=cls._distribution(db, Analytics.browser),
            osDistribution=cls._distribution(db, Analytics.os),
            deviceDistribution=cls._distribution(db, Analytics.device),
        )
