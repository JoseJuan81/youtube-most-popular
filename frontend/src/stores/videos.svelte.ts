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
  const days = { week: 7, month: 30, year: 365 } as const;
  const after = filter.preset === 'today' ? todayIso() : isoNDaysAgo(days[filter.preset]);
  const tomorrow = new Date(); tomorrow.setUTCDate(tomorrow.getUTCDate() + 1);
  return { published_after: dateInputToIso(after), published_before: filter.preset === 'today' ? dateInputToIso(tomorrow.toISOString().slice(0, 10)) : undefined };
};
export class VideosStore {
  state = $state({ status: 'idle' as Status, data: null as VideosResponse | null, channelData: null as ChannelsListResponse | null, error: null as ApiError | null, page: 1, pageSize: DEFAULT_PAGE_SIZE, region: appEnv.defaultRegion as Region | '', language: appEnv.defaultLanguage as Language, sortBy: 'published_desc' as SortBy, channelOrder: 'relevance' as 'relevance' | 'date', channelFilter: null as ChannelId | null, channelId: null as ChannelId | null, videoDuration: 'any' as VideoDuration, topicId: '', mode: 'trending' as Mode, query: '', dateFilter: { preset: 'any' } as DateFilter });
  #searchTimer: ReturnType<typeof setTimeout> | null = null;
  get items() { return this.state.data?.items ?? []; }
  get channels() { return this.state.channelData?.items ?? []; }
  get totalPages() { return this.state.mode === 'channels' ? this.state.channelData?.total_pages ?? 0 : this.state.data?.total_pages ?? 0; }
  get metadata() { return this.state.mode === 'channels' ? this.state.channelData?.metadata ?? null : this.state.data?.metadata ?? null; }
  get isSearching() { return this.state.mode === 'search'; }
  get availableChannels(): AvailableChannel[] { const seen = new Map<ChannelId, string>(); (this.state.data?.items ?? []).forEach(v => seen.set(v.channel_id, v.channel_title)); return [...seen].map(([id, title]) => ({ id, title })).sort((a, b) => a.title.localeCompare(b.title)); }
  async load(): Promise<void> { this.state.status = 'loading'; this.state.error = null; try { const common = { region: this.state.region, language: this.state.language, page: this.state.page, page_size: this.state.pageSize }; if (this.state.mode === 'channels') this.state.channelData = await api.channels.search({ ...common, q: this.state.query, order: this.state.channelOrder, topic_id: this.state.topicId || undefined }); else this.state.data = this.state.mode === 'search' ? await api.videos.search({ ...common, q: this.state.query, sort_by: this.state.sortBy, channel_id: this.state.channelId ?? undefined, video_duration: this.state.videoDuration, ...dateParams(this.state.dateFilter) }) : await api.videos.list({ ...common, sort_by: this.state.sortBy, channel_id: this.state.channelFilter ?? undefined }); this.state.status = 'success'; } catch (e) { this.state.error = e instanceof ApiError ? e : new ApiError('INTERNAL_ERROR', 0, String(e), {}); this.state.status = 'error'; } }
  async setMode(mode: Mode): Promise<void> { if (mode === this.state.mode || (mode === 'search' && this.state.mode === 'trending')) return; this.state.mode = mode === 'search' ? (this.state.query.trim() ? 'search' : 'trending') : mode; this.state.query = ''; this.state.channelFilter = null; this.state.channelId = null; this.state.topicId = ''; this.state.page = 1; await this.load(); }
  setQuery(query: string): void { if (this.#searchTimer) clearTimeout(this.#searchTimer); this.#searchTimer = setTimeout(() => { this.state.query = query; if (this.state.mode !== 'channels') this.state.mode = query.trim() ? 'search' : 'trending'; this.state.page = 1; void this.load(); }, SEARCH_DEBOUNCE_MS); }
  async setDatePreset(preset: DatePreset, after?: string, before?: string): Promise<void> { this.state.dateFilter = { preset, after, before }; this.state.page = 1; await this.load(); }
  async setRegionLanguage(region: Region | '', language: Language) { this.state.region = region; this.state.language = language; this.state.page = 1; await this.load(); }
  async setSortBy(value: SortBy) { this.state.sortBy = value; this.state.page = 1; await this.load(); }
  async setChannelOrder(value: 'relevance' | 'date') { this.state.channelOrder = value; this.state.page = 1; await this.load(); }
  async setChannelFilter(value: ChannelId | null) { this.state.channelFilter = value; this.state.page = 1; await this.load(); }
  async setVideoDuration(value: VideoDuration) { this.state.videoDuration = value; this.state.page = 1; await this.load(); }
  async setTopicId(value: string) { this.state.topicId = value; this.state.page = 1; await this.load(); }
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
}
export const videosStore = new VideosStore();
