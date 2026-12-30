import math
from typing import Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.config import get_settings
from app.exceptions import (
    ConflictException,
    ResourceNotFoundException,
    UnauthorizedException,
)
from app.models import Url, User
from app.schemas import PageResponse, UrlRequest, UrlResponse
from app.utils.short_code import ShortCodeGenerator
from app.utils.snowflake import SnowflakeIdGenerator

settings = get_settings()

_snowflake = SnowflakeIdGenerator(
    worker_id=settings.snowflake_worker_id,
    datacenter_id=settings.snowflake_datacenter_id,
)
short_code_generator = ShortCodeGenerator(_snowflake)

URL_SORT_FIELDS = {
    "id": Url.id,
    "longUrl": Url.long_url,
    "shortCode": Url.short_code,
    "clicks": Url.clicks,
    "createdAt": Url.created_at,
    "expirationDate": Url.expiration_date,
    "lastAccessed": Url.last_accessed,
}


class UrlService:
    """Orchestrates URL creation, lookup, update, deletion, listing, and search."""

    @classmethod
    def _exists_short_code(cls, db: Session, short_code: str) -> bool:
        return db.query(Url.id).filter(Url.short_code == short_code).first() is not None

    @classmethod
    def _map_to_response(cls, url: Url) -> UrlResponse:
        base = settings.base_url if settings.base_url.endswith("/") else settings.base_url + "/"
        return UrlResponse(
            id=url.id,
            longUrl=url.long_url,
            shortUrl=f"{base}{url.short_code}",
            shortCode=url.short_code,
            clicks=url.clicks,
            createdAt=url.created_at,
            expirationDate=url.expiration_date,
            lastAccessed=url.last_accessed,
        )

    @classmethod
    def _fetch_and_validate_ownership(cls, db: Session, url_id: int, current_user: User) -> Url:
        url = db.query(Url).filter(Url.id == url_id).first()
        if url is None:
            raise ResourceNotFoundException(f"URL not found with id: {url_id}")
        if url.user_id is None or url.user_id != current_user.id:
            raise UnauthorizedException("You do not have permission to view or manage this URL.")
        return url

    @classmethod
    def _apply_sort(cls, query, sort_by: str, direction: str):
        column = URL_SORT_FIELDS.get(sort_by, Url.created_at)
        return query.order_by(column.asc() if direction.upper() == "ASC" else column.desc())

    @classmethod
    def _paginate(cls, query, page: int, size: int) -> PageResponse[UrlResponse]:
        page = max(0, page)
        size = max(1, min(size, 100))
        total_elements = query.count()
        total_pages = math.ceil(total_elements / size) if total_elements > 0 else 0
        items = query.offset(page * size).limit(size).all()
        content = [cls._map_to_response(item) for item in items]
        is_last = (page + 1) >= total_pages if total_pages > 0 else True
        return PageResponse(
            content=content,
            pageNumber=page,
            pageSize=size,
            totalElements=total_elements,
            totalPages=total_pages,
            isLast=is_last,
        )

    @classmethod
    def create_short_url(
        cls,
        db: Session,
        request: UrlRequest,
        current_user: Optional[User] = None,
    ) -> UrlResponse:
        if request.customAlias:
            short_code = request.customAlias
            if cls._exists_short_code(db, short_code):
                raise ConflictException(f"Custom alias '{short_code}' is already in use.")
        else:
            short_code = short_code_generator.generate_random_code()
            retries = 1
            while cls._exists_short_code(db, short_code) and retries < 5:
                short_code = short_code_generator.generate_random_code()
                retries += 1
            if cls._exists_short_code(db, short_code):
                short_code = short_code_generator.generate_id_based_code()

        url = Url(
            long_url=request.longUrl,
            short_code=short_code,
            clicks=0,
            expiration_date=request.expirationDate,
            user_id=current_user.id if current_user is not None else None,
        )
        db.add(url)
        db.commit()
        db.refresh(url)
        return cls._map_to_response(url)

    @classmethod
    def get_url_by_id(cls, db: Session, url_id: int, current_user: User) -> UrlResponse:
        url = cls._fetch_and_validate_ownership(db, url_id, current_user)
        return cls._map_to_response(url)

    @classmethod
    def update_url(
        cls,
        db: Session,
        url_id: int,
        request: UrlRequest,
        current_user: User,
    ) -> UrlResponse:
        url = cls._fetch_and_validate_ownership(db, url_id, current_user)
        url.long_url = request.longUrl
        url.expiration_date = request.expirationDate
        db.commit()
        db.refresh(url)
        return cls._map_to_response(url)

    @classmethod
    def delete_url(cls, db: Session, url_id: int, current_user: User) -> None:
        url = cls._fetch_and_validate_ownership(db, url_id, current_user)
        db.delete(url)
        db.commit()

    @classmethod
    def list_user_urls(
        cls,
        db: Session,
        current_user: User,
        page: int = 0,
        size: int = 10,
        sort_by: str = "createdAt",
        direction: str = "DESC",
    ) -> PageResponse[UrlResponse]:
        query = db.query(Url).filter(Url.user_id == current_user.id)
        query = cls._apply_sort(query, sort_by, direction)
        return cls._paginate(query, page, size)

    @classmethod
    def search_user_urls(
        cls,
        db: Session,
        keyword: str,
        current_user: User,
        page: int = 0,
        size: int = 10,
        sort_by: str = "createdAt",
        direction: str = "DESC",
    ) -> PageResponse[UrlResponse]:
        pattern = f"%{keyword.lower()}%"
        query = db.query(Url).filter(
            Url.user_id == current_user.id,
            or_(
                func.lower(Url.long_url).like(pattern),
                func.lower(Url.short_code).like(pattern),
            ),
        )
        query = cls._apply_sort(query, sort_by, direction)
        return cls._paginate(query, page, size)
