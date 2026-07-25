import { describe, expect, it } from 'vitest';

import { computeActiveFilterChips, type ActiveFiltersState } from './activeFilters';

const BASE: ActiveFiltersState = {
  region: '',
  language: 'es' as never,
  sortBy: 'published_desc',
  dateFilter: { preset: 'any' },
  videoDuration: 'any',
  videoFormat: 'any',
  categoryId: '',
  viewCountMin: null,
  channelSize: '',
  channelFilter: null,
  channelId: null,
  topicId: '',
  mode: 'trending',
};

describe('computeActiveFilterChips', () => {
  it('returns no chips when every filter is at its default', () => {
    expect(computeActiveFilterChips(BASE, 'videos', [])).toEqual([]);
  });

  it('labels the duration chip using DURATION_OPTIONS, matching the sidebar', () => {
    const chips = computeActiveFilterChips({ ...BASE, videoDuration: 'medium' }, 'videos', []);
    expect(chips).toHaveLength(1);
    const [chip] = chips;
    expect(chip).toMatchObject({ field: 'duration', label: 'Medios (4-20 min)' });
    expect(chip?.options?.map((o) => o.value)).toEqual(['any', 'short', 'medium', 'long']);
  });

  it('collects multiple active filters in a stable order', () => {
    const chips = computeActiveFilterChips(
      { ...BASE, region: 'ES' as never, videoDuration: 'long', categoryId: '10' },
      'videos',
      []
    );
    expect(chips.map((c) => c.field)).toEqual(['region', 'duration', 'category']);
  });

  it('ignores channelFilter chip while in search mode (it only applies to trending)', () => {
    const chips = computeActiveFilterChips(
      { ...BASE, mode: 'search', channelFilter: 'UCabc' as never },
      'videos',
      []
    );
    expect(chips).toEqual([]);
  });

  it('shows the channel chip in trending mode, labeled from availableChannels', () => {
    const chips = computeActiveFilterChips(
      { ...BASE, channelFilter: 'UCabc' as never },
      'videos',
      [{ id: 'UCabc' as never, title: 'Canal Ejemplo' }]
    );
    expect(chips).toEqual([
      {
        field: 'channel',
        label: 'Canal Ejemplo',
        options: [
          { value: '', label: 'Todos los canales' },
          { value: 'UCabc', label: 'Canal Ejemplo' },
        ],
      },
    ]);
  });

  it('shows a non-editable channelId chip in search mode', () => {
    const chips = computeActiveFilterChips(
      { ...BASE, mode: 'search', channelId: 'UC1234567890123456789012' as never },
      'videos',
      []
    );
    expect(chips).toEqual([{ field: 'channelId', label: 'Canal: UC12345678…' }]);
  });

  it('only surfaces the topic chip in channels view', () => {
    expect(computeActiveFilterChips({ ...BASE, videoDuration: 'long' }, 'channels', [])).toEqual([]);
    const chips = computeActiveFilterChips({ ...BASE, topicId: '/m/04rlf' }, 'channels', []);
    expect(chips).toEqual([
      { field: 'topic', label: 'Música', options: expect.any(Array) },
    ]);
  });

  it('returns no chips for the niches view', () => {
    expect(computeActiveFilterChips({ ...BASE, videoDuration: 'long' }, 'niches', [])).toEqual([]);
  });
});
