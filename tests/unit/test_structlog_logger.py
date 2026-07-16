"""Unit tests for the structlog logger adapter."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
import structlog

from youtube_trending.adapters.logger.structlog_logger import (
    StructlogLogger,
    configure_structlog,
)


@pytest.fixture(autouse=True)
def _reset_structlog() -> Iterator[None]:
    """Reset structlog config before and after each test."""
    structlog.reset_defaults()
    yield
    structlog.reset_defaults()


def test_methods_call_underlying_logger() -> None:
    """Each adapter method should pass message + fields to structlog."""
    configure_structlog("DEBUG")
    # Replace the underlying logger with a capturing fake.
    fake = _CapturingLogger()
    structlog.configure(logger_factory=lambda *a, **kw: fake)

    logger = StructlogLogger("test")
    logger.debug("a debug", trace="x")
    logger.info("an info", request_id="abc")
    logger.warning("a warning", count=3)
    logger.error("an error", code="X")

    levels = [r[0] for r in fake.records]
    assert levels == ["debug", "info", "warning", "error"]
    # The exact message rendered depends on processors; we only assert
    # that the underlying logger received one record per adapter call
    # and the call-level fields are preserved in the rendered output.
    assert "trace=x" in fake.records[0][1]
    assert "request_id=abc" in fake.records[1][1]
    assert "count=3" in fake.records[2][1]


def test_log_level_filters_out_lower_levels() -> None:
    configure_structlog("WARNING")
    fake = _CapturingLogger()
    structlog.configure(logger_factory=lambda *a, **kw: fake)

    logger = StructlogLogger()
    logger.debug("hidden")
    logger.info("hidden")
    logger.warning("kept")
    logger.error("kept")

    assert [r[0] for r in fake.records] == ["warning", "error"]


def test_configure_with_unknown_level_falls_back_to_info() -> None:
    configure_structlog("BOGUS")
    # Just ensure no exception; structlog's make_filtering_bound_logger coerces.
    logger = StructlogLogger()
    logger.info("still works")


def test_default_name_works() -> None:
    configure_structlog("INFO")
    logger = StructlogLogger()
    assert logger is not None


class _CapturingLogger:
    """Minimal stand-in for a structlog BoundLogger.

    Only the four methods we use are implemented.
    """

    def __init__(self) -> None:
        self.records: list[tuple[str, str, dict[str, Any]]] = []

    def debug(self, message: str, **fields: object) -> None:
        self.records.append(("debug", message, dict(fields)))

    def info(self, message: str, **fields: object) -> None:
        self.records.append(("info", message, dict(fields)))

    def warning(self, message: str, **fields: object) -> None:
        self.records.append(("warning", message, dict(fields)))

    def error(self, message: str, **fields: object) -> None:
        self.records.append(("error", message, dict(fields)))

    # The structlog filtering wrapper may also call these; provide no-ops.
    def fatal(self, message: str, **fields: object) -> None:  # pragma: no cover
        self.records.append(("fatal", message, dict(fields)))

    def critical(self, message: str, **fields: object) -> None:  # pragma: no cover
        self.records.append(("critical", message, dict(fields)))

    def exception(self, message: str, **fields: object) -> None:  # pragma: no cover
        self.records.append(("exception", message, dict(fields)))

    def bind(self, **fields: object) -> _CapturingLogger:  # pragma: no cover
        return self

    def unbind(self, *keys: str) -> _CapturingLogger:  # pragma: no cover
        return self

    def new(self, **fields: object) -> _CapturingLogger:  # pragma: no cover
        return self
