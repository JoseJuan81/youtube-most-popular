"""System clock adapter.

Wraps `datetime.now(tz=UTC)` in a `Clock` port so production code can swap
in a fake or frozen clock in tests via DI.
"""

from __future__ import annotations

from datetime import UTC, datetime


class SystemClock:
    """Returns the current UTC time. The only allowed implementation in prod."""

    def now(self) -> datetime:
        return datetime.now(tz=UTC)
