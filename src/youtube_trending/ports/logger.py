"""Logger port.

A minimal structured-logging surface so the application can emit log lines
without depending on a specific logging library. The structlog adapter
implements this; tests can pass a no-op or a capturing fake.
"""

from __future__ import annotations

from typing import Any, Protocol


class Logger(Protocol):
    """Structured logger with the usual severity levels.

    Implementations should accept arbitrary `**fields` and include them in
    the log entry as structured key-value pairs.
    """

    def debug(self, message: str, **fields: Any) -> None:
        """Log a debug-level message."""
        ...

    def info(self, message: str, **fields: Any) -> None:
        """Log an info-level message."""
        ...

    def warning(self, message: str, **fields: Any) -> None:
        """Log a warning-level message."""
        ...

    def error(self, message: str, **fields: Any) -> None:
        """Log an error-level message. May include exception info."""
        ...


__all__ = ["Logger"]
