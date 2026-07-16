"""In-process cache adapter.

Thread-safe via a `threading.Lock`. Single-process, no persistence — when
the app stops, the cache is gone. That is intentional for v1: a Redis or
file-backed adapter can be plugged in later by implementing the `Cache`
port.
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from youtube_trending.domain.models import CachedVideos


class MemoryCacheAdapter:
    """A thread-safe in-memory cache.

    Eviction policy: simple LRU on a configurable max size. When the cache
    is full and a new key is set, the least-recently-used entry is dropped.
    """

    def __init__(self, max_size: int = 16) -> None:
        if max_size < 1:
            msg = f"max_size must be >= 1, got {max_size}"
            raise ValueError(msg)
        self._max_size = max_size
        self._store: OrderedDict[str, CachedVideos] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> CachedVideos | None:
        with self._lock:
            entry = self._store.get(key)
            if entry is not None:
                # Mark as recently used.
                self._store.move_to_end(key)
            return entry

    def set(self, key: str, value: CachedVideos) -> None:
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = value
            while len(self._store) > self._max_size:
                self._store.popitem(last=False)

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)
