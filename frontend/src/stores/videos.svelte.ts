import { api, ApiError } from '$lib/api';
import type { ChannelId, ChannelsListResponse, DatePreset, Language, Region, SortBy, VideoDuration, VideosResponse } from '$lib/types';
import { dateInputToIso, isoNDaysAgo, todayIso } from '$lib/date';
import { appEnv } from '$lib/env';
export type Status = 'idle' | 'loading' | 'success' | 'error';
export type Mode = 'trending' | 'search' | 'channels';
export interface AvailableChannel { id: ChannelId; title: string }
export interface DateFilter { preset: DatePreset; after?: string; before?: string }
const DEFAULT_PAGE_SIZE = 25;
const SEARCH_DEBOUNCE_MS = 300;
const dateParams = (filter: DateFilter): { published_after?: string; published_before?: string } => {
  if (filter.preset === 'any') return {};
  if (filter.preset === 'custom') return { published_after: filter.after ? dateInputToIso(filter.after) : undefined, published_before: filter.before ? dateInputToIso(filter.before) : undefined };
  const days = { week: 7, month: 30, quarter: 90, year: 365 } as const;
  const after = filter.preset === 'today' ? todayIso() : isoNDaysAgo(days[filter.preset]);
  const tomorrow = new Date(); tomorrow.setUTCDate(tomorrow.getUTCDate() + 1);
  return { published_after: dateInputToIso(after), published_before: filter.preset === 'today' ? dateInputToIso(tomorrow.toISOString().slice(0, 10)) : undefined };
};
export class VideosStore {
  state = $state({
    status: 'idle' as Status,
    data: null as VideosResponse | null,
    channelData: null as ChannelsListResponse | null,
    error: null as ApiError | null,
    page: 1,
    pageSize: DEFAULT_PAGE_SIZE,
    region: appEnv.defaultRegion as Region | '',
    language: appEnv.defaultLanguage as Language,
    sortBy: 'published_desc' as SortBy,
    channelOrder: 'relevance' as 'relevance' | 'date',
    channelFilter: null as ChannelId | null,
    channelId: null as ChannelId | null,
    videoDuration: 'any' as VideoDuration,
    topicId: '',
    mode: 'trending' as Mode,
    query: '',
    // Tracks whether the user has explicitly triggered the channels tab
    // (via the "Ver canales" button or by typing a query). When false, the
    // UI shows a prompt instead of auto-loading popular channels. Reset on
    // any mode change so a re-entry to the tab starts from the prompt again.
    channelsInitialized: false,
    // User-controlled visibility for the channel-chip row on the home.
    // Hidden by default — the row takes significant vertical space and
    // most users won't filter by channel on first paint. The user opts in
    // via a toggle button and the choice persists across re-renders until
    // they toggle it back off.
    showChannelChips: false,
    dateFilter: { preset: 'any' } as DateFilter,
    // Mirror of the filter fields editable in FilterDrawer. Read/written by the
    // panel so it can stage changes without firing load() until "Aplicar".
    draft: {
      region: appEnv.defaultRegion as Region | '',
      language: appEnv.defaultLanguage as Language,
      sortBy: 'published_desc' as SortBy,
      channelFilter: null as ChannelId | null,
      channelId: null as ChannelId | null,
      videoDuration: 'any' as VideoDuration,
      topicId: '',
      dateFilter: { preset: 'any' } as DateFilter,
    },
    draftDirty: false,
  });
  #searchTimer: ReturnType<typeof setTimeout> | null = null;
  get items() { return this.state.data?.items ?? []; }
  get channels() { return this.state.channelData?.items ?? []; }
  get totalPages() { return this.state.mode === 'channels' ? this.state.channelData?.total_pages ?? 0 : this.state.data?.total_pages ?? 0; }
  get metadata() { return this.state.mode === 'channels' ? this.state.channelData?.metadata ?? null : this.state.data?.metadata ?? null; }
  get isSearching() { return this.state.mode === 'search'; }
  get availableChannels(): AvailableChannel[] { const seen = new Map<ChannelId, string>(); (this.state.data?.items ?? []).forEach(v => seen.set(v.channel_id, v.channel_title)); return [...seen].map(([id, title]) => ({ id, title })).sort((a, b) => a.title.localeCompare(b.title)); }
  async load(): Promise<void> { this.state.status = 'loading'; this.state.error = null; try { const common = { region: this.state.region, language: this.state.language, page: this.state.page, page_size: this.state.pageSize }; if (this.state.mode === 'channels') this.state.channelData = await api.channels.search({ ...common, q: this.state.query, order: this.state.channelOrder, topic_id: this.state.topicId || undefined }); else this.state.data = this.state.mode === 'search' ? await api.videos.search({ ...common, q: this.state.query, sort_by: this.state.sortBy, channel_id: this.state.channelId ?? undefined, video_duration: this.state.videoDuration, ...dateParams(this.state.dateFilter) }) : await api.videos.list({ ...common, sort_by: this.state.sortBy, channel_id: this.state.channelFilter ?? undefined, video_duration: this.state.videoDuration, ...dateParams(this.state.dateFilter) }); this.state.status = 'success'; } catch (e) { this.state.error = e instanceof ApiError ? e : new ApiError('INTERNAL_ERROR', 0, String(e), {}); this.state.status = 'error'; } }
  async setMode(mode: Mode): Promise<void> { if (mode === this.state.mode || (mode === 'search' && this.state.mode === 'trending')) return; this.state.mode = mode === 'search' ? (this.state.query.trim() ? 'search' : 'trending') : mode; this.state.query = ''; this.state.channelFilter = null; this.state.channelId = null; this.state.topicId = ''; this.state.page = 1; if (this.state.mode === 'channels') { // User opted into the channels tab — show the prompt until they
      // explicitly trigger a load (button or search). Don't fire an API
      // call with an empty `q` here.
      this.state.channelsInitialized = false;
      this.state.status = 'idle';
      this.state.channelData = null;
      return;
    }
    this.state.channelsInitialized = false;
    await this.load();
  }
  /** Toggle the channel-chip row on the home. Persists until the user
   *  flips it back, surviving pagination, filter changes, and channel
   *  selections. */
  toggleChannelChips(): void {
    this.state.showChannelChips = !this.state.showChannelChips;
  }

  /** Trigger the channels tab's "popular channels" mode (called from the
   *  "Ver canales" button). Resets page and forces a fresh load. */
  async discoverPopularChannels(): Promise<void> {
    if (this.state.mode !== 'channels') this.state.mode = 'channels';
    this.state.query = '';
    this.state.topicId = '';
    this.state.page = 1;
    this.state.channelsInitialized = true;
    await this.load();
  }
  setQuery(query: string): void { if (this.#searchTimer) clearTimeout(this.#searchTimer); this.#searchTimer = setTimeout(() => { this.state.query = query; if (this.state.mode !== 'channels') this.state.mode = query.trim() ? 'search' : 'trending'; else this.state.channelsInitialized = true; this.state.page = 1; void this.load(); }, SEARCH_DEBOUNCE_MS); }
  async setDatePreset(preset: DatePreset, after?: string, before?: string): Promise<void> { this.state.dateFilter = { preset, after, before }; this.state.page = 1; await this.load(); }
  async setRegionLanguage(region: Region | '', language: Language) { this.state.region = region; this.state.language = language; this.state.page = 1; await this.load(); }
  async setSortBy(value: SortBy) { this.state.sortBy = value; this.state.page = 1; await this.load(); }
  async setChannelOrder(value: 'relevance' | 'date') { this.state.channelOrder = value; this.state.page = 1; await this.load(); }
  async setChannelFilter(value: ChannelId | null) { this.state.channelFilter = value; this.state.page = 1; await this.load(); }
  async setVideoDuration(value: VideoDuration) { this.state.videoDuration = value; this.state.page = 1; await this.load(); }
  async setTopicId(value: string) { this.state.topicId = value; this.state.page = 1; if (this.state.mode === 'channels') this.state.channelsInitialized = true; await this.load(); }
  async setChannelId(value: ChannelId | null) { this.state.channelId = value; this.state.page = 1; await this.load(); }
  async goToPage(page: number) { this.state.page = Math.max(1, page); await this.load(); }
  async refresh() { if (this.state.mode === 'trending') await api.cache.refresh({ region: this.state.region, language: this.state.language }); await this.load(); }
  async resetFilters(): Promise<void> {
    this.state.sortBy = 'published_desc';
    this.state.videoDuration = 'any';
    this.state.topicId = '';
    this.state.channelFilter = null;
    this.state.channelId = null;
    this.state.dateFilter = { preset: 'any' };
    this.state.page = 1;
    await this.load();
  }
  // ----- Draft state for the FilterDrawer ---------------------------------
  // The drawer's controls read/write `state.draft` so they can stage changes
  // without firing `load()` until the user presses "Aplicar". `draftDirty`
  // tracks whether the draft diverges from the applied `state` so the caller
  // can decide whether to rehydrate on open.
  syncDraftFromState(): void {
    this.state.draft.region = this.state.region;
    this.state.draft.language = this.state.language;
    this.state.draft.sortBy = this.state.sortBy;
    this.state.draft.channelFilter = this.state.channelFilter;
    this.state.draft.channelId = this.state.channelId;
    this.state.draft.videoDuration = this.state.videoDuration;
    this.state.draft.topicId = this.state.topicId;
    this.state.draft.dateFilter = { ...this.state.dateFilter };
    this.state.draftDirty = false;
  }
  setDraftRegionLanguage(region: Region | '', language: Language): void {
    this.state.draft.region = region;
    this.state.draft.language = language;
    this.state.draftDirty = true;
  }
  setDraftSortBy(value: SortBy): void {
    this.state.draft.sortBy = value;
    this.state.draftDirty = true;
  }
  setDraftChannelFilter(value: ChannelId | null): void {
    this.state.draft.channelFilter = value;
    this.state.draftDirty = true;
  }
  setDraftChannelId(value: ChannelId | null): void {
    this.state.draft.channelId = value;
    this.state.draftDirty = true;
  }
  setDraftVideoDuration(value: VideoDuration): void {
    this.state.draft.videoDuration = value;
    this.state.draftDirty = true;
  }
  setDraftTopicId(value: string): void {
    this.state.draft.topicId = value;
    this.state.draftDirty = true;
  }
  setDraftDatePreset(preset: DatePreset, after?: string, before?: string): void {
    this.state.draft.dateFilter = { preset, after, before };
    this.state.draftDirty = true;
  }
  resetDraft(): void {
    this.state.draft.region = appEnv.defaultRegion as Region | '';
    this.state.draft.language = appEnv.defaultLanguage as Language;
    this.state.draft.sortBy = 'published_desc';
    this.state.draft.channelFilter = null;
    this.state.draft.channelId = null;
    this.state.draft.videoDuration = 'any';
    this.state.draft.topicId = '';
    this.state.draft.dateFilter = { preset: 'any' };
    this.state.draftDirty = true;
  }
  async applyDraft(): Promise<void> {
    this.state.region = this.state.draft.region;
    this.state.language = this.state.draft.language;
    this.state.sortBy = this.state.draft.sortBy;
    this.state.channelFilter = this.state.draft.channelFilter;
    this.state.channelId = this.state.draft.channelId;
    this.state.videoDuration = this.state.draft.videoDuration;
    this.state.topicId = this.state.draft.topicId;
    this.state.dateFilter = { ...this.state.draft.dateFilter };
    this.state.page = 1;
    this.state.draftDirty = false;
    await this.load();
  }
}
export const videosStore = new VideosStore();
