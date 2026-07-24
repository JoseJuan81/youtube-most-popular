import type { ChannelId, DatePreset, Language, Region, SortBy, VideoDuration } from '$lib/types';
import {
  DATE_OPTIONS,
  DURATION_OPTIONS,
  LANGUAGE_OPTIONS,
  REGION_OPTIONS,
  SORT_OPTIONS,
  TOPIC_OPTIONS,
} from '$lib/types';
import type { AvailableChannel, Mode } from '$stores/videos';

export type ActiveFilterKey =
  | 'region'
  | 'language'
  | 'sort'
  | 'date'
  | 'duration'
  | 'channelId'
  | 'channelFilter'
  | 'topic';

export interface ActiveFilterChip {
  key: ActiveFilterKey;
  label: string;
}

export interface ActiveFiltersInput {
  view: 'videos' | 'channels' | 'niches';
  mode: Mode;
  region: Region | '';
  language: Language;
  sortBy: SortBy;
  videoDuration: VideoDuration;
  datePreset: DatePreset;
  channelId: ChannelId | null;
  channelFilter: ChannelId | null;
  topicId: string;
  availableChannels: AvailableChannel[];
}

const labelOf = <T>(options: { value: T; label: string }[], value: T, fallback: string): string =>
  options.find((o) => o.value === value)?.label ?? fallback;

const shortId = (id: string): string => (id.length > 10 ? `${id.slice(0, 8)}…` : id);

/**
 * Translates the current filter state into the list of chips shown on the home
 * screen. Pure and UI-agnostic so it can be unit tested. The visibility rules
 * mirror the `activeFilters` counter in Header.svelte.
 */
export function activeFilterChips(input: ActiveFiltersInput): ActiveFilterChip[] {
  const chips: ActiveFilterChip[] = [];

  if (input.region !== '') {
    chips.push({ key: 'region', label: `Región: ${labelOf(REGION_OPTIONS, input.region, input.region)}` });
  }
  if (input.language !== 'es') {
    chips.push({ key: 'language', label: `Idioma: ${labelOf(LANGUAGE_OPTIONS, input.language, input.language)}` });
  }
  if (input.view === 'videos' && input.sortBy !== 'published_desc') {
    chips.push({ key: 'sort', label: `Orden: ${labelOf(SORT_OPTIONS, input.sortBy, input.sortBy)}` });
  }
  if (input.view === 'videos' && input.datePreset !== 'any') {
    chips.push({ key: 'date', label: `Periodo: ${labelOf(DATE_OPTIONS, input.datePreset, input.datePreset)}` });
  }
  if (input.view === 'videos' && input.videoDuration !== 'any') {
    chips.push({
      key: 'duration',
      label: `Duración: ${labelOf(DURATION_OPTIONS, input.videoDuration, input.videoDuration)}`,
    });
  }
  if (input.mode === 'search' && input.channelId) {
    chips.push({ key: 'channelId', label: `Canal: ${shortId(input.channelId)}` });
  }
  if (input.mode === 'trending' && input.channelFilter) {
    const title = input.availableChannels.find((c) => c.id === input.channelFilter)?.title;
    chips.push({ key: 'channelFilter', label: `Canal: ${title ?? shortId(input.channelFilter)}` });
  }
  if (input.view === 'channels' && input.topicId) {
    chips.push({ key: 'topic', label: `Tema: ${labelOf(TOPIC_OPTIONS, input.topicId, input.topicId)}` });
  }

  return chips;
}

export interface FilterOption {
  value: string;
  label: string;
}

/**
 * Options offered when a chip is clicked to edit it inline. Values are strings
 * (the component casts them back to their branded/union types on selection).
 * Keys backed by a free-form value (`channelId`) return `[]` — those chips are
 * not editable inline, only removable. The `date` list omits `custom` on
 * purpose: a custom range needs the drawer's date pickers.
 */
export function filterEditOptions(
  key: ActiveFilterKey,
  availableChannels: AvailableChannel[]
): FilterOption[] {
  switch (key) {
    case 'region':
      return REGION_OPTIONS.map((o) => ({ value: String(o.value), label: o.label }));
    case 'language':
      return LANGUAGE_OPTIONS.map((o) => ({ value: o.value, label: o.label }));
    case 'sort':
      return SORT_OPTIONS.map((o) => ({ value: o.value, label: o.label }));
    case 'duration':
      return DURATION_OPTIONS.map((o) => ({ value: o.value, label: o.label }));
    case 'date':
      return DATE_OPTIONS.filter((o) => o.value !== 'custom').map((o) => ({
        value: o.value,
        label: o.label,
      }));
    case 'topic':
      return TOPIC_OPTIONS.map((o) => ({ value: o.value, label: o.label }));
    case 'channelFilter':
      return [
        { value: '', label: 'Todos los canales' },
        ...availableChannels.map((c) => ({ value: String(c.id), label: c.title })),
      ];
    case 'channelId':
      return [];
  }
}
