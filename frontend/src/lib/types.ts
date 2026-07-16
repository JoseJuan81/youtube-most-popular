// Domain types — TypeScript mirror of the Python domain models in
// `src/youtube_trending/domain/`. Any change here must be reflected in
// the Python side, and vice versa.
//
// Branded primitives use a phantom type so the compiler catches mix-ups
// (e.g. passing a ChannelId where a VideoId is expected).

// ── Branded string primitives ──────────────────────────────────────────────

export type VideoId = string & { readonly __brand: 'VideoId' };
export type ChannelId = string & { readonly __brand: 'ChannelId' };

/** ISO 3166-1 alpha-2, e.g. "ES", "US". Always upper-case on the wire. */
export type Region = string & { readonly __brand: 'Region' };

/** ISO 639-1, e.g. "es", "en". Always lower-case on the wire. */
export type Language = string & { readonly __brand: 'Language' };

// ── Value objects ──────────────────────────────────────────────────────────

export interface Thumbnail {
  url: string;
  width: number;
  height: number;
}

export interface Video {
  id: VideoId;
  title: string;
  channel_title: string;
  channel_id: ChannelId;
  view_count: number;
  /** ISO 8601 with timezone. */
  published_at: string;
  thumbnail: Thumbnail;
}

/** Derived: canonical YouTube watch URL for a given video id. */
export const videoUrl = (id: VideoId): string =>
  `https://www.youtube.com/watch?v=${id}`;

export interface CachedVideos {
  videos: readonly Video[];
  /** ISO 8601 with timezone. */
  fetched_at: string;
  ttl_seconds: number;
}

export const isFresh = (entry: CachedVideos, nowMs: number = Date.now()): boolean => {
  const fetchedMs = Date.parse(entry.fetched_at);
  if (Number.isNaN(fetchedMs)) return false;
  return nowMs - fetchedMs < entry.ttl_seconds * 1000;
};

// ── Pagination request / response ──────────────────────────────────────────

export interface PageRequest {
  page: number;
  page_size: number;
  region?: Region;
  language?: Language;
  category_id?: number;
}

export interface VideosResponseMetadata {
  region: Region;
  language: Language;
  /** ISO 8601 with timezone. */
  fetched_at: string;
  cache_ttl_seconds: number;
  source: 'youtube_data_api_v3';
}

export interface VideosResponse {
  items: Video[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
  metadata: VideosResponseMetadata;
}

// ── Error contract ─────────────────────────────────────────────────────────

/** Mirrors the codes in `src/youtube_trending/domain/errors.py`. */
export type ApiErrorCode =
  | 'INVALID_REGION'
  | 'INVALID_LANGUAGE'
  | 'INVALID_PAGE'
  | 'YOUTUBE_API_KEY_MISSING'
  | 'YOUTUBE_QUOTA_EXCEEDED'
  | 'YOUTUBE_NETWORK_ERROR'
  | 'YOUTUBE_PARSE_ERROR'
  | 'INTERNAL_ERROR';

export interface ApiErrorBody {
  code: ApiErrorCode;
  message: string;
  details?: Record<string, unknown>;
}

export interface ApiErrorResponse {
  error: ApiErrorBody;
}

/** Type guard: is this a parsed API error response? */
export const isApiError = (value: unknown): value is ApiErrorResponse => {
  if (typeof value !== 'object' || value === null) return false;
  const e = (value as { error?: unknown }).error;
  if (typeof e !== 'object' || e === null) return false;
  const code = (e as { code?: unknown }).code;
  return typeof code === 'string';
};

// ── Health ─────────────────────────────────────────────────────────────────

export interface HealthResponse {
  status: 'ok';
  version: string;
  uptime_seconds?: number;
}

// ── Cache refresh ──────────────────────────────────────────────────────────

export interface CacheRefreshResponse {
  items_refreshed: number;
  /** ISO 8601 with timezone. */
  fetched_at: string;
}
