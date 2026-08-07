export type VideoId = string & { readonly __brand: 'VideoId' };
export type ChannelId = string & { readonly __brand: 'ChannelId' };
export type Region = string & { readonly __brand: 'Region' };
export type Language = string & { readonly __brand: 'Language' };
export type SortBy = 'views_desc' | 'published_desc' | 'views_asc' | 'published_asc' | 'outlier_desc';
export type DatePreset = 'any' | 'today' | 'week' | 'month' | 'year' | 'custom';
export type VideoDuration = 'any' | 'short' | 'medium' | 'long';
export type VideoFormat = 'any' | 'shorts' | 'long_form';
export const REGION_OPTIONS = [
  { code: '', label: 'Global' },
  { code: 'ES', label: 'España' },
  { code: 'MX', label: 'México' },
  { code: 'US', label: 'Estados Unidos' },
  { code: 'AR', label: 'Argentina' },
  { code: 'CO', label: 'Colombia' },
  { code: 'CL', label: 'Chile' },
  { code: 'PE', label: 'Perú' },
  { code: 'GB', label: 'Reino Unido' },
  { code: 'DE', label: 'Alemania' },
  { code: 'FR', label: 'Francia' },
  { code: 'IT', label: 'Italia' },
  { code: 'PT', label: 'Portugal' },
  { code: 'BR', label: 'Brasil' },
  { code: 'CA', label: 'Canadá' },
  { code: 'AU', label: 'Australia' },
  { code: 'JP', label: 'Japón' },
  { code: 'KR', label: 'Corea del Sur' },
  { code: 'IN', label: 'India' },
  { code: 'RU', label: 'Rusia' },
] as { code: Region | ''; label: string }[];
export const LANGUAGE_OPTIONS = [
  { code: 'es', label: 'Español' }, { code: 'en', label: 'English' },
] as { code: Language; label: string }[];
export const DATE_PRESET_OPTIONS: { value: DatePreset; label: string }[] = [
  { value: 'any', label: 'Cualquier fecha' }, { value: 'today', label: 'Hoy' },
  { value: 'week', label: 'Semana' }, { value: 'month', label: 'Mes' },
  { value: 'year', label: 'Año' }, { value: 'custom', label: 'Personalizado' },
];
export const DURATION_OPTIONS: { value: VideoDuration; label: string }[] = [
  { value: 'any', label: 'Cualquier duración' }, { value: 'short', label: 'Cortos (<4 min)' },
  { value: 'medium', label: 'Medios (4-20 min)' }, { value: 'long', label: 'Largos (>20 min)' },
];
export const FORMAT_OPTIONS: { value: VideoFormat; label: string }[] = [
  { value: 'any', label: 'Cualquier formato' }, { value: 'shorts', label: 'Shorts (≤60s)' },
  { value: 'long_form', label: 'Long-form (>60s)' },
];
export const TOPIC_OPTIONS: { value: string; label: string }[] = [
  { value: '', label: 'Todos los temas' }, { value: '/m/04rlf', label: 'Música' },
  { value: '/m/05zjc', label: 'Gaming' }, { value: '/m/06ntj', label: 'Deportes' },
  { value: '/m/02jxn', label: 'Entretenimiento' }, { value: '/m/025rk_c', label: 'Estilo de vida' },
  { value: '/m/0kt45', label: 'Sociedad' },
];
// YouTube numeric videoCategoryId values (distinct from the `/m/...` topic ids).
// The 15 "assignable" categories — same set YouTube Studio's upload form offers
// (verified live against videoCategories.list?hl=es-419; every other id in that
// endpoint, e.g. Shorts/Documental/Anime, is classification-only, not assignable).
export const CATEGORY_OPTIONS: { value: string; label: string }[] = [
  { value: '', label: 'Todas las categorías' },
  { value: '29', label: 'Activismo y organizaciones sin fines de lucro' },
  { value: '2', label: 'Automóviles y vehículos' },
  { value: '28', label: 'Ciencia y tecnología' },
  { value: '1', label: 'Cine y animación' },
  { value: '23', label: 'Comedia' },
  { value: '17', label: 'Deportes' },
  { value: '27', label: 'Educación' },
  { value: '24', label: 'Entretenimiento' },
  { value: '26', label: 'Instructivos y estilo' },
  { value: '15', label: 'Mascotas y animales' },
  { value: '10', label: 'Música' },
  { value: '25', label: 'Noticias y política' },
  { value: '22', label: 'Personas y blogs' },
  { value: '19', label: 'Viajes y eventos' },
  { value: '20', label: 'Videojuegos' },
];
// Minimum-views presets → view_count_min (empty = no floor).
export const VIEW_MIN_OPTIONS: { value: string; label: string }[] = [
  { value: '', label: 'Sin mínimo' }, { value: '10000', label: '10 mil+' },
  { value: '100000', label: '100 mil+' }, { value: '500000', label: '500 mil+' },
  { value: '1000000', label: '1 millón+' },
];
// Channel-size presets → [subscriber_min, subscriber_max] (a bound may be undefined).
export const CHANNEL_SIZE_OPTIONS: { value: string; label: string; min?: number; max?: number }[] = [
  { value: '', label: 'Cualquier tamaño' },
  { value: 'lt10k', label: '<10K', max: 9999 },
  { value: 'lt100k', label: '<100K', max: 99999 },
  { value: 'lt1m', label: '<1M', max: 999999 },
  { value: 'gt1m', label: '>1M', min: 1000000 },
];
export const SORT_OPTIONS: { value: SortBy; label: string }[] = [
  { value: 'published_desc', label: 'Más recientes' }, { value: 'views_desc', label: 'Más vistos' },
  { value: 'outlier_desc', label: 'Outlier / replicables' },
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
export interface Video { id: VideoId; title: string; channel_title: string; channel_id: ChannelId; view_count: number; published_at: string; thumbnail: Thumbnail; duration_seconds?: number; channel_subscriber_count?: number | null; views_per_subscriber?: number | null; is_outlier?: boolean }
export type NicheVerdict = 'EXPLOITABLE' | 'PROMISING' | 'CROWDED' | 'DEAD';
export interface NicheChannel { id?: ChannelId; channel_id?: ChannelId; title?: string; channel_title?: string; subscriber_count: number | null; video_count?: number | null; video_count_in_results?: number; view_count?: number | null; avg_views_per_video?: number | null; views_per_subscriber?: number | null }
export interface NicheComponents { demand: number; supply_weakness: number; monetization_potential: number }
export interface NicheScore { query?: string; score: number; verdict: NicheVerdict; components: NicheComponents; top_channels: NicheChannel[]; top_video_stats: { median_views: number; median_age_days: number; median_views_per_day: number; oldest_video_age_days?: number; newest_video_age_days?: number }; explanation: string }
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
