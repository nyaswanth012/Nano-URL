import logging
from datetime import datetime, timezone
from typing import Optional

from app.database import SessionLocal
from app.models import Analytics, Url
from app.utils.user_agent import UserAgentParser

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Captures redirect click analytics asynchronously in a background task."""

    @staticmethod
    def capture_redirect_analytics(
        url_id: int,
        user_agent: Optional[str],
        client_ip: Optional[str],
        referrer: Optional[str],
    ) -> None:
        logger.info("Capturing analytics for URL ID: %d", url_id)
        db = SessionLocal()
        try:
            url = db.query(Url).filter(Url.id == url_id).first()
            if url is None:
                logger.warning("Could not capture analytics. URL with ID %d was deleted.", url_id)
                return

            url.clicks = (url.clicks or 0) + 1
            url.last_accessed = datetime.now(timezone.utc)

            entry = Analytics(
                url_id=url.id,
                browser=UserAgentParser.get_browser(user_agent),
                os=UserAgentParser.get_operating_system(user_agent),
                device=UserAgentParser.get_device_type(user_agent),
                ip_address=client_ip,
                referrer=referrer.strip() if referrer and referrer.strip() else "Direct",
            )
            db.add(entry)
            db.commit()
        except Exception:
            db.rollback()
            logger.exception("Failed to capture analytics for URL ID: %d", url_id)
        finally:
            db.close()
