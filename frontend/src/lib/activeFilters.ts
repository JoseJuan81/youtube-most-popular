/** Derives the chips shown on the home page for currently-applied filters.
 *
 * Pure by design: takes a duck-typed slice of the store's state (no import of
 * the store itself, to keep this a leaf module) and returns display-ready
 * chip descriptors. The Svelte layer maps `field` back to the right store
 * setter when a chip's dropdown option is picked or its "x" is pressed.
 */

import type { ChannelId, DatePreset, Language, Region, SortBy, VideoDuration, VideoFormat } from './types';
import {
  CATEGORY_OPTIONS,
  CHANNEL_SIZE_OPTIONS,
  DATE_PRESET_OPTIONS,
  DURATION_OPTIONS,
  FORMAT_OPTIONS,
  LANGUAGE_OPTIONS,
  REGION_OPTIONS,
  SORT_OPTIONS,
  TOPIC_OPTIONS,
  VIEW_MIN_OPTIONS,
} from './types';

export type ActiveFilterField =
  | 'region' | 'language' | 'sort' | 'date' | 'duration' | 'format'
  | 'category' | 'views' | 'channelSize' | 'channel' | 'channelId' | 'topic';

export interface ActiveFilterOption { value: string; label: string }
export interface ActiveFilterChip {
  field: ActiveFilterField;
  label: string;
  /** Present when the chip opens a picker; absent for the free-text channelId chip. */
  options?: ActiveFilterOption[];
}

export interface ActiveFiltersState {
  region: Region | '';
  language: Language;
  sortBy: SortBy;
  dateFilter: { preset: DatePreset };
  videoDuration: VideoDuration;
  videoFormat: VideoFormat;
  categoryId: string;
  viewCountMin: number | null;
  channelSize: string;
  channelFilter: ChannelId | null;
  channelId: ChannelId | null;
  topicId: string;
  mode: 'trending' | 'search' | 'channels';
}

export interface AvailableChannel { id: ChannelId; title: string }

export function computeActiveFilterChips(
  state: ActiveFiltersState,
  view: 'videos' | 'channels' | 'niches',
  availableChannels: AvailableChannel[]
): ActiveFilterChip[] {
  if (view === 'channels') {
    if (!state.topicId) return [];
    const label = TOPIC_OPTIONS.find((o) => o.value === state.topicId)?.label ?? state.topicId;
    return [{ field: 'topic', label, options: TOPIC_OPTIONS }];
  }
  if (view !== 'videos') return [];

  const chips: ActiveFilterChip[] = [];

  if (state.region) {
    chips.push({
      field: 'region',
      label: REGION_OPTIONS.find((r) => r.code === state.region)?.label ?? state.region,
      options: REGION_OPTIONS.map((r) => ({ value: r.code, label: r.label })),
    });
  }
  if (state.language !== 'es') {
    chips.push({
      field: 'language',
      label: LANGUAGE_OPTIONS.find((l) => l.code === state.language)?.label ?? state.language,
      options: LANGUAGE_OPTIONS.map((l) => ({ value: l.code, label: l.label })),
    });
  }
  if (state.sortBy !== 'published_desc') {
    chips.push({
      field: 'sort',
      label: SORT_OPTIONS.find((o) => o.value === state.sortBy)?.label ?? state.sortBy,
      options: SORT_OPTIONS,
    });
  }
  if (state.dateFilter.preset !== 'any') {
    chips.push({
      field: 'date',
      label: DATE_PRESET_OPTIONS.find((o) => o.value === state.dateFilter.preset)?.label ?? state.dateFilter.preset,
      options: DATE_PRESET_OPTIONS,
    });
  }
  if (state.videoDuration !== 'any') {
    chips.push({
      field: 'duration',
      label: DURATION_OPTIONS.find((o) => o.value === state.videoDuration)?.label ?? state.videoDuration,
      options: DURATION_OPTIONS,
    });
  }
  if (state.videoFormat !== 'any') {
    chips.push({
      field: 'format',
      label: FORMAT_OPTIONS.find((o) => o.value === state.videoFormat)?.label ?? state.videoFormat,
      options: FORMAT_OPTIONS,
    });
  }
  if (state.categoryId) {
    chips.push({
      field: 'category',
      label: CATEGORY_OPTIONS.find((o) => o.value === state.categoryId)?.label ?? state.categoryId,
      options: CATEGORY_OPTIONS,
    });
  }
  if (state.viewCountMin != null) {
    const asString = String(state.viewCountMin);
    chips.push({
      field: 'views',
      label: VIEW_MIN_OPTIONS.find((o) => o.value === asString)?.label ?? asString,
      options: VIEW_MIN_OPTIONS,
    });
  }
  if (state.channelSize) {
    chips.push({
      field: 'channelSize',
      label: CHANNEL_SIZE_OPTIONS.find((o) => o.value === state.channelSize)?.label ?? state.channelSize,
      options: CHANNEL_SIZE_OPTIONS,
    });
  }
  if (state.mode === 'trending' && state.channelFilter) {
    const options = [
      { value: '', label: 'Todos los canales' },
      ...availableChannels.map((c) => ({ value: c.id as string, label: c.title })),
    ];
    chips.push({
      field: 'channel',
      label: availableChannels.find((c) => c.id === state.channelFilter)?.title ?? state.channelFilter,
      options,
    });
  }
  if (state.mode === 'search' && state.channelId) {
    chips.push({ field: 'channelId', label: `Canal: ${state.channelId.slice(0, 10)}…` });
  }

  return chips;
}
