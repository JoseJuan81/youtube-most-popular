import { api, ApiError } from '$lib/api';
import type { ChannelId, ChannelsListResponse, DatePreset, Language, Region, SortBy, VideoDuration, VideoFormat, VideosResponse } from '$lib/types';
import { CHANNEL_SIZE_OPTIONS } from '$lib/types';
import { dateInputToIso, isoNDaysAgo, todayIso } from '$lib/date';
import { appEnv } from '$lib/env';
export type Status = 'idle' | 'loading' | 'success' | 'error';
export type Mode = 'trending' | 'search' | 'channels';
export interface AvailableChannel { id: ChannelId; title: string }
export interface DateFilter { preset: DatePreset; after?: string; before?: string }
const DEFAULT_PAGE_SIZE = 25;
const dateParams = (filter: DateFilter): { published_after?: string; published_before?: string } => {
  if (filter.preset === 'any') return {};
  if (filter.preset === 'custom') return { published_after: filter.after ? dateInputToIso(filter.after) : undefined, published_before: filter.before ? dateInputToIso(filter.before) : undefined };
  const days = { week: 7, month: 30, quarter: 90, year: 365 } as const;
  const after = filter.preset === 'today' ? todayIso() : isoNDaysAgo(days[filter.preset]);
  const tomorrow = new Date(); tomorrow.setUTCDate(tomorrow.getUTCDate() + 1);
  return { published_after: dateInputToIso(after), published_before: filter.preset === 'today' ? dateInputToIso(tomorrow.toISOString().slice(0, 10)) : undefined };
};
export class VideosStore {
  state = $state({ status: 'idle' as Status, data: null as VideosResponse | null, channelData: null as ChannelsListResponse | null, error: null as ApiError | null, page: 1, pageSize: DEFAULT_PAGE_SIZE, region: appEnv.defaultRegion as Region | '', language: appEnv.defaultLanguage as Language, sortBy: 'published_desc' as SortBy, channelOrder: 'relevance' as 'relevance' | 'date', channelFilter: null as ChannelId | null, channelId: null as ChannelId | null, videoDuration: 'any' as VideoDuration, topicId: '', mode: 'trending' as Mode, query: '', dateFilter: { preset: 'any' } as DateFilter, categoryId: '', viewCountMin: null as number | null, viewCountMax: null as number | null, videoFormat: 'any' as VideoFormat, channelSize: '', subscriberMin: null as number | null, subscriberMax: null as number | null });
  #videoParams() { const s = this.state; return { sort_by: s.sortBy, video_duration: s.videoDuration === 'any' ? undefined : s.videoDuration, ...dateParams(s.dateFilter), video_category_id: s.categoryId ? Number(s.categoryId) : undefined, view_count_min: s.viewCountMin ?? undefined, view_count_max: s.viewCountMax ?? undefined, video_format: s.videoFormat === 'any' ? undefined : s.videoFormat, subscriber_min: s.subscriberMin ?? undefined, subscriber_max: s.subscriberMax ?? undefined }; }
  get items() { return this.state.data?.items ?? []; }
  get channels() { return this.state.channelData?.items ?? []; }
  get totalPages() { return this.state.mode === 'channels' ? this.state.channelData?.total_pages ?? 0 : this.state.data?.total_pages ?? 0; }
  get metadata() { return this.state.mode === 'channels' ? this.state.channelData?.metadata ?? null : this.state.data?.metadata ?? null; }
  get isSearching() { return this.state.mode === 'search'; }
  get channelsNeedQuery(): boolean { return this.state.mode === 'channels' && !this.state.query.trim(); }
  get availableChannels(): AvailableChannel[] { const seen = new Map<ChannelId, string>(); (this.state.data?.items ?? []).forEach(v => seen.set(v.channel_id, v.channel_title)); return [...seen].map(([id, title]) => ({ id, title })).sort((a, b) => a.title.localeCompare(b.title)); }
  async load(): Promise<void> {
    if (this.channelsNeedQuery) { this.state.channelData = null; this.state.error = null; this.state.status = 'idle'; return; }
    this.state.status = 'loading'; this.state.error = null;
    try {
      const common = { region: this.state.region, language: this.state.language, page: this.state.page, page_size: this.state.pageSize };
      if (this.state.mode === 'channels') this.state.channelData = await api.channels.search({ ...common, q: this.state.query, order: this.state.channelOrder, topic_id: this.state.topicId || undefined });
      else this.state.data = this.state.mode === 'search' ? await api.videos.search({ ...common, q: this.state.query, channel_id: this.state.channelId ?? undefined, ...this.#videoParams() }) : await api.videos.list({ ...common, channel_id: this.state.channelFilter ?? undefined, ...this.#videoParams() });
      this.state.status = 'success';
    } catch (e) {
      this.state.error = e instanceof ApiError ? e : new ApiError('INTERNAL_ERROR', 0, String(e), {});
      this.state.status = 'error';
    }
  }
  async setMode(mode: Mode): Promise<void> { if (mode === this.state.mode || (mode === 'search' && this.state.mode === 'trending')) return; this.state.mode = mode === 'search' ? (this.state.query.trim() ? 'search' : 'trending') : mode; this.state.channelFilter = null; this.state.channelId = null; this.state.topicId = ''; this.state.page = 1; await this.load(); }
  setQuery(query: string): void { this.state.query = query; }
  async submitQuery(): Promise<void> { if (!this.state.query.trim()) return; if (this.state.mode !== 'channels') this.state.mode = 'search'; this.state.page = 1; await this.load(); }
  async clearQuery(): Promise<void> { this.state.query = ''; if (this.state.mode === 'search') this.state.mode = 'trending'; this.state.page = 1; await this.load(); }
  setDatePreset(preset: DatePreset, after?: string, before?: string): void { this.state.dateFilter = { preset, after, before }; }
  setRegionLanguage(region: Region | '', language: Language): void { this.state.region = region; this.state.language = language; }
  setSortBy(value: SortBy): void { this.state.sortBy = value; }
  async setChannelOrder(value: 'relevance' | 'date'): Promise<void> { this.state.channelOrder = value; this.state.page = 1; await this.load(); }
  setChannelFilter(value: ChannelId | null): void { this.state.channelFilter = value; }
  setVideoDuration(value: VideoDuration): void { this.state.videoDuration = value; }
  setCategory(value: string): void { this.state.categoryId = value; }
  setViewMin(value: number | null): void { this.state.viewCountMin = value; }
  setVideoFormat(value: VideoFormat): void { this.state.videoFormat = value; }
  setChannelSize(value: string): void { const o = CHANNEL_SIZE_OPTIONS.find(x => x.value === value); this.state.channelSize = value; this.state.subscriberMin = o?.min ?? null; this.state.subscriberMax = o?.max ?? null; }
  setTopicId(value: string): void { this.state.topicId = value; }
  setChannelId(value: ChannelId | null): void { this.state.channelId = value; }
  async applyFilters(): Promise<void> { this.state.page = 1; await this.load(); }
  async goToPage(page: number) { this.state.page = Math.max(1, page); await this.load(); }
  async refresh() { if (this.state.mode === 'trending') await api.cache.refresh({ region: this.state.region, language: this.state.language }); await this.load(); }
  async resetFilters(): Promise<void> {
    this.state.sortBy = 'published_desc';
    this.state.videoDuration = 'any';
    this.state.topicId = '';
    this.state.channelFilter = null;
    this.state.channelId = null;
    this.state.dateFilter = { preset: 'any' };
    this.state.categoryId = '';
    this.state.viewCountMin = null;
    this.state.viewCountMax = null;
    this.state.videoFormat = 'any';
    this.state.channelSize = '';
    this.state.subscriberMin = null;
    this.state.subscriberMax = null;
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
