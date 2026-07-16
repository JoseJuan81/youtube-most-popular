/** Videos store — Svelte 5 runes class.
 *
 * One reactive instance per app. Holds the current page, loading state,
 * and the latest response (or the last error). Components subscribe via
 * `$bind` and trigger `load()` / `refresh()`.
 *
 * Designed so the UI never blocks on a fetch: it observes `state.loading`
 * and renders the appropriate skeleton / list / error view.
 */

import { api, ApiError } from '$lib/api';
import type { Language, Region, VideosResponse } from '$lib/types';
import { appEnv } from '$lib/env';

export type Status = 'idle' | 'loading' | 'success' | 'error';

export interface VideosState {
  status: Status;
  data: VideosResponse | null;
  error: ApiError | null;
  page: number;
  pageSize: number;
  region: Region;
  language: Language;
}

const DEFAULT_PAGE_SIZE = 25;

export class VideosStore {
  state = $state<VideosState>({
    status: 'idle',
    data: null,
    error: null,
    page: 1,
    pageSize: DEFAULT_PAGE_SIZE,
    region: appEnv.defaultRegion as Region,
    language: appEnv.defaultLanguage as Language,
  });

  /** Derived: the items to render on the current page. */
  get items() {
    return this.state.data?.items ?? [];
  }

  /** Derived: total pages (0 when there's no data). */
  get totalPages() {
    return this.state.data?.total_pages ?? 0;
  }

  /** Derived: metadata block (region/language/fetched_at/...). */
  get metadata() {
    return this.state.data?.metadata ?? null;
  }

  /** Fetch a page using the current region/language/page/pageSize. */
  async load(): Promise<void> {
    this.state.status = 'loading';
    this.state.error = null;
    try {
      const data = await api.videos.list({
        region: this.state.region,
        language: this.state.language,
        page: this.state.page,
        page_size: this.state.pageSize,
      });
      this.state.data = data;
      this.state.status = 'success';
    } catch (e) {
      this.state.error = e instanceof ApiError ? e : new ApiError('INTERNAL_ERROR', 0, String(e), {});
      this.state.status = 'error';
    }
  }

  /** Force-refresh the server cache and reload the current page. */
  async refresh(): Promise<void> {
    try {
      await api.cache.refresh({
        region: this.state.region,
        language: this.state.language,
      });
    } catch (e) {
      // Cache-refresh failures are non-fatal for the UI; surface as error
      // so the header can show a banner, but don't override an existing
      // successful data load.
      this.state.error = e instanceof ApiError ? e : new ApiError('INTERNAL_ERROR', 0, String(e), {});
      this.state.status = 'error';
      return;
    }
    await this.load();
  }

  /** Switch region and language; resets page to 1. */
  async setRegionLanguage(region: Region, language: Language): Promise<void> {
    this.state.region = region;
    this.state.language = language;
    this.state.page = 1;
    await this.load();
  }

  /** Jump to a specific page (1-based). */
  async goToPage(page: number): Promise<void> {
    if (page < 1) page = 1;
    this.state.page = page;
    await this.load();
  }
}

/** A single shared instance — Phase 6 components consume this directly. */
export const videosStore = new VideosStore();
