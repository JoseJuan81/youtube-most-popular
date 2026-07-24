export type VideoId = string & { readonly __brand: 'VideoId' };
export type ChannelId = string & { readonly __brand: 'ChannelId' };
export type Region = string & { readonly __brand: 'Region' };
export type Language = string & { readonly __brand: 'Language' };
export type SortBy = 'views_desc' | 'published_desc' | 'views_asc' | 'published_asc';
export type DatePreset = 'any' | 'today' | 'week' | 'month' | 'quarter' | 'year' | 'custom';
export type VideoDuration = 'any' | 'short' | 'medium' | 'long';
export const DURATION_OPTIONS: { value: VideoDuration; label: string }[] = [
  { value: 'any', label: 'Cualquier duración' }, { value: 'short', label: 'Cortos (<4 min)' },
  { value: 'medium', label: 'Medios (4-20 min)' }, { value: 'long', label: 'Largos (>20 min)' },
];
export const TOPIC_OPTIONS: { value: string; label: string }[] = [
  { value: '', label: 'Todos los temas' }, { value: '/m/04rlf', label: 'Música' },
  { value: '/m/05zjc', label: 'Gaming' }, { value: '/m/06ntj', label: 'Deportes' },
  { value: '/m/02jxn', label: 'Entretenimiento' }, { value: '/m/025rk_c', label: 'Estilo de vida' },
  { value: '/m/0kt45', label: 'Sociedad' },
];
export const SORT_OPTIONS: { value: SortBy; label: string }[] = [
  { value: 'published_desc', label: 'Más recientes' }, { value: 'views_desc', label: 'Más vistos' },
];
export const REGION_OPTIONS: { value: Region | ''; label: string }[] = [
  { value: '', label: 'Global' }, { value: 'ES' as Region, label: 'España' },
  { value: 'US' as Region, label: 'Estados Unidos' }, { value: 'MX' as Region, label: 'México' },
];
export const LANGUAGE_OPTIONS: { value: Language; label: string }[] = [
  { value: 'es' as Language, label: 'Español' },
  { value: 'en' as Language, label: 'Inglés' },
  { value: 'pt' as Language, label: 'Portugués' },
  { value: 'fr' as Language, label: 'Francés' },
  { value: 'de' as Language, label: 'Alemán' },
  { value: 'it' as Language, label: 'Italiano' },
  { value: 'ja' as Language, label: 'Japonés' },
  { value: 'ko' as Language, label: 'Coreano' },
  { value: 'zh' as Language, label: 'Chino' },
  { value: 'ru' as Language, label: 'Ruso' },
  { value: 'hi' as Language, label: 'Hindi' },
];
export const DATE_OPTIONS: { value: DatePreset; label: string }[] = [
  { value: 'any', label: 'Cualquier fecha' }, { value: 'today', label: 'Hoy' },
  { value: 'week', label: 'Semana' }, { value: 'month', label: 'Mes' },
  { value: 'quarter', label: '3 meses' }, { value: 'year', label: 'Año' },
  { value: 'custom', label: 'Personalizado' },
];
export interface Thumbnail { url: string; width: number; height: number }
export interface Video { id: VideoId; title: string; channel_title: string; channel_id: ChannelId; view_count: number; published_at: string; thumbnail: Thumbnail; duration_seconds?: number }
export type NicheVerdict = 'EXPLOITABLE' | 'PROMISING' | 'CROWDED' | 'DEAD';
export interface NicheChannel { id?: ChannelId; channel_id?: ChannelId; title?: string; channel_title?: string; subscriber_count: number | null; video_count: number | null; view_count?: number | null; avg_views_per_video?: number | null; views_per_subscriber?: number | null }
export interface NicheScore { query?: string; score: number; verdict: NicheVerdict; demand: number; supply_weakness: number; monetization_potential: number; top_channels: NicheChannel[]; top_video_stats: { median_views: number; median_age_days: number; median_views_per_day: number }; explanation: string }
export const videoUrl = (id: VideoId): string => `https://www.youtube.com/watch?v=${id}`;
export const channelUrl = (id: ChannelId): string => `https://www.youtube.com/channel/${id}`;
export interface Channel { id: ChannelId; title: string; description: string; thumbnail: Thumbnail; published_at: string; subscriber_count: number | null; video_count: number | null; custom_url: string | null; channel_url: string }
export const channelExternalUrl = (channel: Channel): string => channel.custom_url ? `https://www.youtube.com/${channel.custom_url.replace(/^\//, '')}` : channelUrl(channel.id);
export interface CachedVideos { videos: readonly Video[]; fetched_at: string; ttl_seconds: number }
export const isFresh = (entry: CachedVideos, nowMs = Date.now()): boolean => { const fetchedMs = Date.parse(entry.fetched_at); return !Number.isNaN(fetchedMs) && nowMs - fetchedMs < entry.ttl_seconds * 1000; };
export interface PageRequest { page: number; page_size: number; region?: Region; language?: Language; category_id?: number; sort_by?: SortBy; channel_id?: ChannelId }
export interface VideosResponseMetadata { region: Region; language: Language; fetched_at: string; cache_ttl_seconds: number; source: 'youtube_data_api_v3'; query?: string | null }
export interface VideosResponse { items: Video[]; page: number; page_size: number; total: number; total_pages: number; metadata: VideosResponseMetadata }
export interface ChannelListMetadata { region: Region; language: Language; fetched_at: string; query: string }
export type ChannelsResponseMetadata = ChannelListMetadata;
export interface ChannelsListResponse { items: Channel[]; page: number; page_size: number; total: number; total_pages: number; metadata: ChannelListMetadata }
export type ApiErrorCode = 'INVALID_REGION' | 'INVALID_LANGUAGE' | 'INVALID_PAGE' | 'INVALID_CHANNEL' | 'INVALID_QUERY' | 'INVALID_DATE_RANGE' | 'INVALID_TOPIC' | 'YOUTUBE_API_KEY_MISSING' | 'YOUTUBE_QUOTA_EXCEEDED' | 'YOUTUBE_NETWORK_ERROR' | 'YOUTUBE_PARSE_ERROR' | 'INTERNAL_ERROR';
export interface ApiErrorBody { code: ApiErrorCode; message: string; details?: Record<string, unknown> }
export interface ApiErrorResponse { error: ApiErrorBody }
export const isApiError = (value: unknown): value is ApiErrorResponse => { if (typeof value !== 'object' || value === null) return false; const e = (value as { error?: unknown }).error; if (typeof e !== 'object' || e === null) return false; return typeof (e as { code?: unknown }).code === 'string'; };
export interface HealthResponse { status: 'ok'; version: string; uptime_seconds?: number }
export interface CacheRefreshResponse { items_refreshed: number; fetched_at: string }
