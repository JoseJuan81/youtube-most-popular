import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiError, api } from './api';
import type {
  CacheRefreshResponse,
  HealthResponse,
  Language,
  Region,
  VideosResponse,
} from './types';

const API_BASE = 'http://localhost:8000';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  });
}

function errorEnvelope(code: string, message: string, details: Record<string, unknown> = {}) {
  return { error: { code, message, details } };
}

beforeEach(() => {
  // Pretend the dev server is at :8000 so the client uses absolute URLs.
  vi.stubEnv('VITE_API_BASE_URL', API_BASE);
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe('api.videos.list', () => {
  it('returns parsed VideosResponse on 200', async () => {
    const payload: VideosResponse = {
      items: [],
      page: 1,
      page_size: 25,
      total: 0,
      total_pages: 0,
      metadata: {
        region: 'ES' as Region,
        language: 'es' as Language,
        fetched_at: '2026-07-16T10:00:00Z',
        cache_ttl_seconds: 3600,
        source: 'youtube_data_api_v3',
      },
    };
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(payload));

    const data = await api.videos.list();
    expect(data).toEqual(payload);
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const url = new URL(fetchSpy.mock.calls[0]![0] as string);
    expect(url.pathname).toBe('/api/v1/videos');
  });

  it('passes query parameters', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse({}));
    await api.videos.list({ region: 'US' as Region, language: 'en' as Language, page: 2, page_size: 10, sort_by: 'published_desc' });
    const url = new URL((globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0]![0] as string);
    expect(url.searchParams.get('region')).toBe('US');
    expect(url.searchParams.get('language')).toBe('en');
    expect(url.searchParams.get('page')).toBe('2');
    expect(url.searchParams.get('page_size')).toBe('10');
    expect(url.searchParams.get('sort_by')).toBe('published_desc');
  });

  it('omits sort_by when not provided', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse({}));
    await api.videos.list({ region: 'US' as Region });
    const url = new URL((globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0]![0] as string);
    expect(url.searchParams.has('sort_by')).toBe(false);
  });

  it('throws ApiError on error envelope', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(errorEnvelope('YOUTUBE_QUOTA_EXCEEDED', 'Quota exceeded'), 503),
    );
    await expect(api.videos.list()).rejects.toMatchObject({
      code: 'YOUTUBE_QUOTA_EXCEEDED',
      status: 503,
    });
  });

  it('throws YOUTUBE_NETWORK_ERROR on fetch rejection', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('NetworkError'));
    await expect(api.videos.list()).rejects.toBeInstanceOf(ApiError);
    await expect(api.videos.list()).rejects.toMatchObject({ code: 'YOUTUBE_NETWORK_ERROR' });
  });

  it('throws INTERNAL_ERROR on unparseable body', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response('not json', { status: 500 }),
    );
    await expect(api.videos.list()).rejects.toMatchObject({
      code: 'INTERNAL_ERROR',
      status: 500,
    });
  });
});

describe('api.videos.search', () => {
  it('hits /api/v1/videos/search and forwards params + q', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse({}));
    await api.videos.search({
      q: 'pilates',
      region: 'ES' as Region,
      language: 'es' as Language,
      page: 2,
      page_size: 10,
      sort_by: 'views_desc',
      video_duration: 'medium',
    });
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const url = new URL(fetchSpy.mock.calls[0]![0] as string);
    expect(url.pathname).toBe('/api/v1/videos/search');
    expect(url.searchParams.get('q')).toBe('pilates');
    expect(url.searchParams.get('region')).toBe('ES');
    expect(url.searchParams.get('language')).toBe('es');
    expect(url.searchParams.get('page')).toBe('2');
    expect(url.searchParams.get('page_size')).toBe('10');
    expect(url.searchParams.get('sort_by')).toBe('views_desc');
    expect(url.searchParams.get('video_duration')).toBe('medium');
  });

  it('forwards channel_id when provided', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse({}));
    await api.videos.search({
      q: 'espiritualidad',
      channel_id: 'UCabc' as unknown as import('./types').ChannelId,
    });
    const url = new URL((globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0]![0] as string);
    expect(url.searchParams.get('channel_id')).toBe('UCabc');
  });

  it('throws ApiError on error envelope', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(errorEnvelope('INVALID_QUERY', 'Query too short'), 400),
    );
    await expect(api.videos.search({ q: 'a' })).rejects.toMatchObject({
      code: 'INVALID_QUERY',
      status: 400,
    });
  });
});

describe('api.channels.search', () => {
  it('forwards topic_id when provided', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse({}));
    await api.channels.search({ q: 'música', topic_id: '/m/04rlf' });
    const url = new URL((globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0]![0] as string);
    expect(url.pathname).toBe('/api/v1/channels/search');
    expect(url.searchParams.get('topic_id')).toBe('/m/04rlf');
  });
});

describe('api.cache.refresh', () => {
  it('returns parsed CacheRefreshResponse on 200', async () => {
    const payload: CacheRefreshResponse = {
      items_refreshed: 250,
      fetched_at: '2026-07-16T10:00:00Z',
    };
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(payload));
    const data = await api.cache.refresh({ region: 'US' as Region });
    expect(data).toEqual(payload);
    const url = new URL((globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0]![0] as string);
    expect(url.pathname).toBe('/api/v1/cache/refresh');
    expect(url.searchParams.get('region')).toBe('US');
  });

  it('throws ApiError on 503', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(errorEnvelope('YOUTUBE_API_KEY_MISSING', 'Missing key'), 503),
    );
    await expect(api.cache.refresh()).rejects.toMatchObject({
      code: 'YOUTUBE_API_KEY_MISSING',
    });
  });
});

describe('api.health.get', () => {
  it('returns parsed HealthResponse', async () => {
    const payload: HealthResponse = { status: 'ok', version: '0.1.0' };
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(jsonResponse(payload));
    const data = await api.health.get();
    expect(data.status).toBe('ok');
    expect(data.version).toBe('0.1.0');
  });
});
