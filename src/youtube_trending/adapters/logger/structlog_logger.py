"""structlog-backed logger adapter.

`structlog` must be configured once at app startup via `configure_structlog`
(below). The adapter then wraps a `BoundLogger` from the configured chain.
Tests can replace the underlying logger with a fake.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import structlog

LoggerFactory = Callable[..., structlog.stdlib.BoundLogger]


def configure_structlog(log_level: str = "INFO") -> None:
    """Configure structlog for the whole app. Call once at startup.

    - ISO timestamps in UTC.
    - Log level + named fields rendered as `key=value`.
    - Goes to stdout via `PrintLoggerFactory` (no external handler config).
    """
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.dev.ConsoleRenderer(colors=False),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper(), logging.INFO)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


class StructlogLogger:
    """Thin wrapper around a configured structlog BoundLogger.

    Accepts arbitrary keyword fields and forwards them to the underlying
    logger so they appear as `key=value` in the output.
    """

    def __init__(self, name: str | None = None) -> None:
        self._log = structlog.get_logger(name) if name else structlog.get_logger()

    def debug(self, message: str, **fields: Any) -> None:
        self._log.debug(message, **fields)

    def info(self, message: str, **fields: Any) -> None:
        self._log.info(message, **fields)

    def warning(self, message: str, **fields: Any) -> None:
        self._log.warning(message, **fields)

    def error(self, message: str, **fields: Any) -> None:
        self._log.error(message, **fields)
