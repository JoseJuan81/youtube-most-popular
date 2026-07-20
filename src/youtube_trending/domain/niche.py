"""Niche-opportunity score domain types (Feature 2).

Pure value objects + the two helper functions that compute the
monetization and demand sub-scores. Everything here is data + pure
functions — no I/O, no datetime.now, no YouTube calls. The application
layer (`application.score_niche`) orchestrates these with the
repository port.

Why a separate module? Keeping `models.py` under the 300 LOC cap forced
this split. The niche types have a self-contained lifecycle (scoring,
verdict, cache) and only depend on `Language` / `Region` / `ChannelId`
from the base models.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from youtube_trending.domain.models import ChannelId, Language, Region, Video


# ── keyword table for the monetization heuristic ────────────────────────────
#
# Each tuple is `(score, keywords)`. The application iterates in order and
# returns the first match, so order encodes priority: high-CPM niches
# (finance, tech) win over saturated low-CPM niches (music covers).
#
# Substrings are matched against the lowercase query — no regex, no
# stemming — because niche-discovery queries are usually 1-2 words and
# partial matches ("invers" → "inversión") would otherwise miss.

_MONETIZATION_KEYWORDS: Final[tuple[tuple[int, tuple[str, ...]], ...]] = (
    (90, ("finanz", "invers", "cripto", "trading")),
    (60, ("salud", "fitness", "dieta", "meditacion", "yoga")),
    (75, ("tecnolog", "software", "ia ", "programacion", "python")),
    (40, ("game", "gaming", "minecraft", "roblox", "fortnite")),
    (20, ("música", "music", "song", "cover")),
    (30, ("vlog", "humor", "comedia", "chiste")),
    (50, ("belleza", "makeup", "skincare")),
    (70, ("marketing", "seo", "emprendimiento")),
)

_DEFAULT_MONETIZATION: Final = 50


def monetization_potential(query: str) -> int:
    """Return a [0, 100] monetization score for a free-form query.

    Pure function: case-insensitive substring match against the
    `_MONETIZATION_KEYWORDS` table. Returns the first match (highest
    priority in declaration order) or `_DEFAULT_MONETIZATION` when no
    keyword matches.
    """
    lowered = query.lower()
    for score, keywords in _MONETIZATION_KEYWORDS:
        if any(token in lowered for token in keywords):
            return score
    return _DEFAULT_MONETIZATION


def demand_component(total_results: int) -> float:
    """Map YouTube `pageInfo.totalResults` to a [0, 100] demand score.

    Logarithmic scale: 1K → 0, 1M → 100. Values below 1K (or non-positive)
    clamp to 0; values above 1M clamp to 100. Pure function — the
    caller passes the raw integer from the API and gets back a float in
    `[0.0, 100.0]`.
    """
    if total_results < 1000:
        return 0.0
    raw = (math.log10(total_results) - math.log10(1_000)) / (
        math.log10(1_000_000) - math.log10(1_000)
    ) * 100.0
    return min(max(raw, 0.0), 100.0)


# ── value objects ───────────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class TopChannel:
    """A channel that appears in the top results for a niche search.

    `video_count_in_results` is how many of the top videos the channel
    owns — a high count with low subscribers means the niche is
    winnable (small channels ranking).
    """

    id: ChannelId
    title: str
    subscriber_count: int | None
    video_count_in_results: int


@dataclass(frozen=True, slots=True)
class TopVideoStats:
    """Aggregate statistics over the top-10 results for a niche.

    `median_views_per_day` is the key supply-strength signal: a high
    value (>10K/day) means the top players are very strong, a low
    value (<100/day) means the niche is wide open.
    """

    median_views: int
    median_age_days: int
    median_views_per_day: int
    oldest_video_age_days: int
    newest_video_age_days: int


@dataclass(frozen=True, slots=True)
class NicheComponents:
    """The three sub-scores that make up the final niche score."""

    demand: float
    supply_weakness: float
    monetization_potential: float


@dataclass(frozen=True, slots=True)
class NicheScore:
    """Result of the niche-opportunity score use case.

    `score` is the weighted blend of the three components (0-100);
    `verdict` is the qualitative bucket the UI surfaces alongside.
    """

    query: str
    region: Region | None
    language: Language
    n_results: int
    total_results_youtube: int
    score: int
    verdict: str  # EXPLOITABLE / PROMISING / CROWDED / DEAD
    components: NicheComponents
    top_channels: tuple[TopChannel, ...]
    top_video_stats: TopVideoStats
    explanation: str


@dataclass(frozen=True, slots=True)
class CachedNicheScore:
    """Cache entry for a niche-score computation."""

    score: NicheScore
    fetched_at: datetime
    ttl_seconds: int

    def is_fresh(self, now: datetime | None = None) -> bool:
        reference = now if now is not None else datetime.now(tz=UTC)
        elapsed = (reference - self.fetched_at).total_seconds()
        return elapsed < self.ttl_seconds


@dataclass(frozen=True, slots=True)
class SearchForScoringResult:
    """Port result for `fetch_search_for_scoring`.

    Carries the enriched videos alongside YouTube's
    `pageInfo.totalResults` so the application layer can compute both
    the supply-side (top-10 stats) and demand-side (total reach) signals
    from a single repo call.
    """

    videos: tuple[Video, ...]
    total_results_youtube: int


__all__ = [
    "CachedNicheScore",
    "NicheComponents",
    "NicheScore",
    "SearchForScoringResult",
    "TopChannel",
    "TopVideoStats",
    "demand_component",
    "monetization_potential",
]
