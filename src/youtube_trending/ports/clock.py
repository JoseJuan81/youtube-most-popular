"""Clock port.

A swappable "now" so the application can be tested deterministically.
Production wires the system clock; tests wire a frozen or manual clock.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from datetime import datetime


class Clock(Protocol):
    """Abstract wall clock."""

    def now(self) -> datetime:
        """Return the current time (timezone-aware, UTC)."""
        ...


__all__ = ["Clock"]
