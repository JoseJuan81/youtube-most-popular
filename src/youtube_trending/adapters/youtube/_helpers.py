"""Small helpers shared by the YouTube HTTP adapter.

Pure functions (no I/O). Kept separate from `client.py` so the adapter
class stays focused on the request/response flow.
"""

from __future__ import annotations

from typing import Any

import httpx

QUOTA_ERROR_REASON: str = "quotaExceeded"


def is_quota_exceeded(response: httpx.Response) -> bool:
    """Return True if the 403 body indicates the daily quota is exhausted."""
    try:
        body: Any = response.json()
    except Exception:
        return False
    if not isinstance(body, dict):
        return False
    error = body.get("error")
    if not isinstance(error, dict):
        return False
    errors = error.get("errors", [])
    if not isinstance(errors, list):
        return False
    return any(isinstance(e, dict) and e.get("reason") == QUOTA_ERROR_REASON for e in errors)


def chunked(items: list[str], size: int) -> list[list[str]]:
    """Split `items` into consecutive chunks of at most `size` items."""
    if size < 1:
        raise ValueError(f"chunk size must be >= 1, got {size}")
    return [items[i : i + size] for i in range(0, len(items), size)]


__all__ = ["chunked", "is_quota_exceeded"]
