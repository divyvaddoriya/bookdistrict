"""Error handler middleware for global exception handling."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

try:
    import psycopg
    from psycopg import OperationalError as PsycopgOperationalError
    from psycopg import IntegrityError as PsycopgIntegrityError
except ImportError:
    # Fallback if psycopg is not available
    PsycopgOperationalError = Exception  # type: ignore
    PsycopgIntegrityError = Exception  # type: ignore

from app.schemas.errors import ErrorCode, BookingError

logger = logging.getLogger(__name__)


async def error_handler_middleware(request: Request, call_next):
    """
    Global error handler middleware.
    
    Catches unhandled exceptions and returns structured error responses.
    Logs errors with context for debugging.
    """
    try:
        return await call_next(request)
    except BookingError:
        # BookingError exceptions are already handled by exception handlers
        raise
    except (PsycopgOperationalError, PsycopgIntegrityError) as exc:
        # Database errors
        error_id = str(uuid.uuid4())
        logger.error(
            f"Database error [{error_id}]: {exc}",
            exc_info=True,
            extra={
                "error_id": error_id,
                "path": request.url.path,
                "method": request.method,
                "client": request.client.host if request.client else None
            }
        )
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Database error",
                "error_code": ErrorCode.DATABASE_ERROR.value,
                "details": {
                    "details": "Database operation failed",
                    "error_id": error_id
                },
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    except Exception as exc:
        # Unhandled exceptions
        error_id = str(uuid.uuid4())
        logger.error(
            f"Unhandled exception [{error_id}]: {exc}",
            exc_info=True,
            extra={
                "error_id": error_id,
                "path": request.url.path,
                "method": request.method,
                "client": request.client.host if request.client else None
            }
        )
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Internal server error",
                "error_code": ErrorCode.INTERNAL_ERROR.value,
                "details": {
                    "details": "An unexpected error occurred",
                    "error_id": error_id
                },
                "timestamp": datetime.utcnow().isoformat()
            }
        )


def register_exception_handlers(app):
    """
    Register custom exception handlers for the FastAPI application.
    
    Handles:
    - RequestValidationError: Pydantic validation errors
    - StarletteHTTPException: HTTP exceptions (including BookingError)
    - BookingError: Custom booking system errors
    """
    
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError
    ):
        """
        Handle Pydantic validation errors.
        
        Returns structured error response with field-level validation details.
        """
        logger.warning(
            f"Validation error on {request.method} {request.url.path}: {exc.errors()}",
            extra={
                "path": request.url.path,
                "method": request.method,
                "errors": exc.errors()
            }
        )
        
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "Validation failed",
                "error_code": ErrorCode.VALIDATION_FAILED.value,
                "details": {
                    "errors": exc.errors()
                },
                "timestamp": datetime.utcnow().isoformat()
            }
        )
    
    @app.exception_handler(BookingError)
    async def booking_error_handler(
        request: Request,
        exc: BookingError
    ):
        """
        Handle custom BookingError exceptions.
        
        Returns the structured error response from the exception.
        """
        logger.info(
            f"BookingError on {request.method} {request.url.path}: {exc.error_code.value}",
            extra={
                "path": request.url.path,
                "method": request.method,
                "error_code": exc.error_code.value,
                "status_code": exc.status_code
            }
        )
        
        # BookingError already has the correct detail structure
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.detail
        )
    
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request,
        exc: StarletteHTTPException
    ):
        """
        Handle Starlette HTTP exceptions.
        
        If detail is already a dict (from BookingError), use it.
        Otherwise, wrap in standard format.
        """
        # If detail is already a dict with our structure, use it
        if isinstance(exc.detail, dict) and "error_code" in exc.detail:
            return JSONResponse(
                status_code=exc.status_code,
                content=exc.detail
            )
        
        # Otherwise, wrap in standard format
        logger.info(
            f"HTTP exception on {request.method} {request.url.path}: {exc.status_code}",
            extra={
                "path": request.url.path,
                "method": request.method,
                "status_code": exc.status_code,
                "detail": exc.detail
            }
        )
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": _get_error_message_for_status(exc.status_code),
                "error_code": f"HTTP_{exc.status_code}",
                "details": {
                    "details": str(exc.detail) if exc.detail else ""
                },
                "timestamp": datetime.utcnow().isoformat()
            }
        )


def _get_error_message_for_status(status_code: int) -> str:
    """Get a user-friendly error message for HTTP status codes."""
    messages = {
        400: "Bad request",
        401: "Unauthorized",
        403: "Forbidden",
        404: "Not found",
        405: "Method not allowed",
        409: "Conflict",
        422: "Validation failed",
        429: "Too many requests",
        500: "Internal server error",
        502: "Bad gateway",
        503: "Service unavailable",
        504: "Gateway timeout"
    }
    return messages.get(status_code, "Error")
