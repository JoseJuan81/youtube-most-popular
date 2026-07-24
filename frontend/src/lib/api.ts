import type { ApiErrorCode, CacheRefreshResponse, ChannelId, ChannelsListResponse, HealthResponse, Language, NicheScore, Region, SortBy, VideoDuration, VideosResponse } from './types';
import { isApiError } from './types';
import { appEnv } from './env';
export class ApiError extends Error { readonly code: ApiErrorCode; readonly status: number; readonly details: Record<string, unknown>; constructor(code: ApiErrorCode, status: number, message: string, details: Record<string, unknown>) { super(message); this.name = 'ApiError'; this.code = code; this.status = status; this.details = details; } }
export interface ListParams { region?: Region | ''; language?: Language; page?: number; page_size?: number; category_id?: number; sort_by?: SortBy; channel_id?: ChannelId; video_duration?: VideoDuration; published_after?: string; published_before?: string }
async function request<T>(
  method: 'GET' | 'POST',
  path: string,
  params: Record<string, string | number | undefined> = {},
  options: { keepEmpty?: readonly string[] } = {}
): Promise<T> {
  const url = new URL(`${appEnv.apiBaseUrl}${path}`, window.location.origin);
  const keepEmpty = new Set(options.keepEmpty ?? []);
  Object.entries(params)
    .filter(([k, v]) => {
      if (v === undefined || v === null) return false;
      if (keepEmpty.has(k)) return true;
      return `${v}` !== '';
    })
    .forEach(([k, v]) => url.searchParams.set(k, String(v)));
  let response: Response;
  try {
    response = await fetch(url.toString(), { method, headers: { Accept: 'application/json' } });
  } catch (e) {
    throw new ApiError('YOUTUBE_NETWORK_ERROR', 0, `Network error: ${(e as Error).message}`, {});
  }
  if (!response.ok) {
    let body: unknown;
    try {
      body = await response.json();
    } catch {
      throw new ApiError('INTERNAL_ERROR', response.status, response.statusText || 'Unknown error', {});
    }
    if (isApiError(body)) throw new ApiError(body.error.code, response.status, body.error.message, body.error.details ?? {});
    throw new ApiError('INTERNAL_ERROR', response.status, 'Unexpected response shape', {});
  }
  return (await response.json()) as T;
}
export interface VideosApi { list(params?: ListParams): Promise<VideosResponse>; search(params: ListParams & { q: string }): Promise<VideosResponse> }
export interface ChannelsApi { search(params: { q: string; region?: Region | ''; language?: Language; page?: number; page_size?: number; order?: 'relevance' | 'date'; topic_id?: string }): Promise<ChannelsListResponse> }
export interface CacheApi { refresh(params?: { region?: Region | ''; language?: Language }): Promise<CacheRefreshResponse> }
export interface HealthApi { get(): Promise<HealthResponse> }
export const api = {
  videos: {
    list: (p: ListParams = {}) => request<VideosResponse>('GET', '/api/v1/videos', { ...p }),
    search: (p: ListParams & { q: string }) => request<VideosResponse>('GET', '/api/v1/videos/search', { ...p }),
  },
  channels: {
    // `q` is always forwarded — even when empty — so the backend can switch
    // into "popular channels" mode on first open of the channels tab.
    search: (p: Parameters<ChannelsApi['search']>[0]) =>
      request<ChannelsListResponse>('GET', '/api/v1/channels/search', { ...p }, { keepEmpty: ['q'] }),
  },
  niches: { score: (p: { q: string; region?: Region | ''; language?: Language }) => request<NicheScore>('GET', '/api/v1/niches/score', p) },
  cache: { refresh: (p: { region?: Region | ''; language?: Language } = {}) => request<CacheRefreshResponse>('POST', '/api/v1/cache/refresh', p) },
  health: { get: () => request<HealthResponse>('GET', '/api/v1/health') },
} as const;

