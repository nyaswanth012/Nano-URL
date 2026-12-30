import logging
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class BaseAppException(Exception):
    """Base application exception mapping to a standardized HTTP error response."""

    status_code: int = 500

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class BadRequestException(BaseAppException):
    status_code = 400


class UnauthorizedException(BaseAppException):
    status_code = 401


class ForbiddenException(BaseAppException):
    status_code = 403


class ResourceNotFoundException(BaseAppException):
    status_code = 404


class ConflictException(BaseAppException):
    status_code = 409


def error_payload(
    message: str,
    errors: Optional[List[dict]] = None,
) -> dict:
    """Build standardized JSON error response payload."""
    return {
        "success": False,
        "message": message,
        "errors": errors,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers producing consistent ApiErrorResponse JSON."""

    @app.exception_handler(BaseAppException)
    async def handle_app_exception(_request: Request, exc: BaseAppException):
        logger.warning("%s: %s", exc.__class__.__name__, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(exc.message),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError):
        field_errors = []
        for err in exc.errors():
            loc = [str(part) for part in err.get("loc", []) if part != "body"]
            field = ".".join(loc) if loc else "request"
            msg = err.get("msg", "Invalid value")
            # Strip Pydantic's "Value error, " prefix for cleaner messages
            if msg.startswith("Value error, "):
                msg = msg[len("Value error, "):]
            field_errors.append({"field": field, "message": msg})
        logger.warning("Validation failed: %d field error(s)", len(field_errors))
        return JSONResponse(
            status_code=400,
            content=error_payload("Request validation failed", field_errors),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_request: Request, exc: StarletteHTTPException):
        message = str(exc.detail) if exc.detail else "Request error"
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(message),
        )

    @app.exception_handler(Exception)
    async def handle_general_exception(_request: Request, exc: Exception):
        logger.exception("Unhandled exception caught: %s", exc)
        return JSONResponse(
            status_code=500,
            content=error_payload(
                "An unexpected server error occurred. Please contact system support."
            ),
        )
