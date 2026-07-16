/** Typed API client for the YouTube Trending backend.
 *
 * One module, one responsibility: turn HTTP requests into typed responses
 * (or throw an `ApiError` that carries the server's error envelope).
 *
 * - Uses native `fetch` (no extra deps).
 * - Routes through Vite's `/api` dev proxy when no `VITE_API_BASE_URL` is set.
 * - Maps every non-2xx response into an `ApiError` with the parsed envelope.
 */

import type {
  ApiErrorCode,
  CacheRefreshResponse,
  HealthResponse,
  Language,
  Region,
  VideosResponse,
} from './types';
import { isApiError } from './types';
import { appEnv } from './env';

// ── Public error type ──────────────────────────────────────────────────────

/** Error thrown by the API client when the server returns a non-2xx. */
export class ApiError extends Error {
  readonly code: ApiErrorCode;
  readonly status: number;
  readonly details: Record<string, unknown>;

  constructor(code: ApiErrorCode, status: number, message: string, details: Record<string, unknown>) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

// ── Internal fetch wrapper ─────────────────────────────────────────────────

interface ListParams {
  region?: Region;
  language?: Language;
  page?: number;
  page_size?: number;
  category_id?: number;
}

async function get<T>(path: string, params: Record<string, string | number | undefined> = {}): Promise<T> {
  const url = new URL(`${appEnv.apiBaseUrl}${path}`, window.location.origin);
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && `${v}` !== '') url.searchParams.set(k, String(v));
  }

  let response: Response;
  try {
    response = await fetch(url.toString(), {
      method: 'GET',
      headers: { Accept: 'application/json' },
    });
  } catch (e) {
    // Network-level failure (DNS, offline, CORS, etc.).
    throw new ApiError('YOUTUBE_NETWORK_ERROR', 0, `Network error: ${(e as Error).message}`, {});
  }

  if (!response.ok) {
    await throwApiError(response);
  }

  return (await response.json()) as T;
}

async function post<T>(path: string, params: Record<string, string | number | undefined> = {}): Promise<T> {
  const url = new URL(`${appEnv.apiBaseUrl}${path}`, window.location.origin);
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && `${v}` !== '') url.searchParams.set(k, String(v));
  }

  let response: Response;
  try {
    response = await fetch(url.toString(), {
      method: 'POST',
      headers: { Accept: 'application/json' },
    });
  } catch (e) {
    throw new ApiError('YOUTUBE_NETWORK_ERROR', 0, `Network error: ${(e as Error).message}`, {});
  }

  if (!response.ok) {
    await throwApiError(response);
  }

  return (await response.json()) as T;
}

async function throwApiError(response: Response): Promise<never> {
  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new ApiError('INTERNAL_ERROR', response.status, response.statusText || 'Unknown error', {});
  }

  if (isApiError(body)) {
    throw new ApiError(body.error.code, response.status, body.error.message, body.error.details ?? {});
  }

  throw new ApiError('INTERNAL_ERROR', response.status, 'Unexpected response shape', {});
}

// ── Public API surface ─────────────────────────────────────────────────────

export interface VideosApi {
  /** Fetch one page of trending videos. */
  list(params?: ListParams): Promise<VideosResponse>;
}

export interface CacheApi {
  /** Force-refresh the server-side cache for a region/language. */
  refresh(params?: { region?: Region; language?: Language }): Promise<CacheRefreshResponse>;
}

export interface HealthApi {
  /** Liveness probe. */
  get(): Promise<HealthResponse>;
}

export const api = {
  videos: {
    async list(params: ListParams = {}): Promise<VideosResponse> {
      return get<VideosResponse>('/api/v1/videos', {
        region: params.region,
        language: params.language,
        page: params.page,
        page_size: params.page_size,
        category_id: params.category_id,
      });
    },
  },
  cache: {
    async refresh(params: { region?: Region; language?: Language } = {}): Promise<CacheRefreshResponse> {
      return post<CacheRefreshResponse>('/api/v1/cache/refresh', params);
    },
  },
  health: {
    async get(): Promise<HealthResponse> {
      return get<HealthResponse>('/api/v1/health');
    },
  },
} as const;

export type { ListParams };
