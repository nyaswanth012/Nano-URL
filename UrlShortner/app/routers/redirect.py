from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.exceptions import BadRequestException, ResourceNotFoundException
from app.models import Url
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/r", tags=["Redirect Engine"])


def _get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for and forwarded_for.strip():
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.get(
    "/{short_code}",
    status_code=status.HTTP_302_FOUND,
    summary="Redirect to target URL",
    description="Performs a temporary HTTP 302 redirect to the original destination URL, firing off background analytics processing.",
)
def redirect_to_target(
    short_code: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    url = db.query(Url).filter(Url.short_code == short_code).first()
    if url is None:
        raise ResourceNotFoundException(f"Short URL mapping not found for code: {short_code}")

    if url.expiration_date is not None:
        exp = url.expiration_date
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            raise BadRequestException("This short URL has expired.")

    user_agent = request.headers.get("user-agent")
    referrer = request.headers.get("referer")
    client_ip = _get_client_ip(request)

    background_tasks.add_task(
        AnalyticsService.capture_redirect_analytics,
        url.id,
        user_agent,
        client_ip,
        referrer,
    )

    return RedirectResponse(url=url.long_url, status_code=status.HTTP_302_FOUND)
