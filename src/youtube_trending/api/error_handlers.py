"""DomainError → HTTP error mapping.

A single handler catches `DomainError` (the base class of every domain error).
The error carries `code`, `http_status`, `message`, and `details` — we just
unwrap them into the standard `ErrorEnvelope` and return a `JSONResponse`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from youtube_trending.api.schemas import ErrorEnvelope
from youtube_trending.domain.errors import DomainError

if TYPE_CHECKING:
    from youtube_trending.ports.logger import Logger


def register_error_handlers(app: FastAPI, logger: Logger) -> None:
    """Install domain-error → JSON-response handlers on `app`."""

    @app.exception_handler(DomainError)
    async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
        # Log server-side so we keep an audit trail even on 4xx/5xx.
        logger.warning(
            "domain.error",
            code=exc.code,
            status=exc.http_status,
            description=exc.message,
        )
        envelope = ErrorEnvelope.from_domain(exc)
        return JSONResponse(
            status_code=exc.http_status,
            content=envelope.model_dump(mode="json"),
        )


__all__ = ["register_error_handlers"]
