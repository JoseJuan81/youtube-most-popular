import { describe, expect, it } from 'vitest';

import { activeFilterChips, filterEditOptions, type ActiveFiltersInput } from './activeFilters';
import type { ChannelId, Language, Region } from './types';

const base = (overrides: Partial<ActiveFiltersInput> = {}): ActiveFiltersInput => ({
  view: 'videos',
  mode: 'search',
  region: '',
  language: 'es' as Language,
  sortBy: 'published_desc',
  videoDuration: 'any',
  datePreset: 'any',
  channelId: null,
  channelFilter: null,
  topicId: '',
  availableChannels: [],
  ...overrides,
});

const keys = (input: ActiveFiltersInput) => activeFilterChips(input).map((c) => c.key);
const labels = (input: ActiveFiltersInput) => activeFilterChips(input).map((c) => c.label);

describe('activeFilterChips', () => {
  it('returns no chips when everything is at its default', () => {
    expect(activeFilterChips(base())).toEqual([]);
  });

  it('shows a region chip with the human label', () => {
    expect(labels(base({ region: 'ES' as Region }))).toContain('Región: España');
  });

  it('falls back to the raw code for unknown regions', () => {
    expect(labels(base({ region: 'JP' as Region }))).toContain('Región: JP');
  });

  it('shows a language chip only when not the default', () => {
    expect(keys(base({ language: 'es' as Language }))).not.toContain('language');
    expect(labels(base({ language: 'en' as Language }))).toContain('Idioma: Inglés');
  });

  it('shows the sort chip when not the default order', () => {
    expect(labels(base({ sortBy: 'views_desc' }))).toContain('Orden: Más vistos');
  });

  it('shows sort/period/duration in the videos view in both trending and search modes', () => {
    expect(labels(base({ mode: 'search', videoDuration: 'long' }))).toContain(
      'Duración: Largos (>20 min)'
    );
    expect(labels(base({ mode: 'trending', videoDuration: 'long' }))).toContain(
      'Duración: Largos (>20 min)'
    );
    expect(labels(base({ mode: 'trending', datePreset: 'month' }))).toContain('Periodo: Mes');
    expect(labels(base({ mode: 'trending', sortBy: 'views_desc' }))).toContain('Orden: Más vistos');
  });

  it('hides sort/period/duration outside the videos view', () => {
    const channels = keys(
      base({ view: 'channels', mode: 'channels', sortBy: 'views_desc', videoDuration: 'long', datePreset: 'month' })
    );
    expect(channels).not.toContain('sort');
    expect(channels).not.toContain('duration');
    expect(channels).not.toContain('date');
  });

  it('shows the period chip in the videos view', () => {
    expect(labels(base({ mode: 'search', datePreset: 'month' }))).toContain('Periodo: Mes');
  });

  it('shows a truncated channel-id chip in search mode', () => {
    const id = 'UCabcdefghijklmnopqrstuv' as ChannelId;
    expect(labels(base({ mode: 'search', channelId: id }))).toContain('Canal: UCabcdef…');
  });

  it('resolves the channel title from availableChannels in trending mode', () => {
    const id = 'UCabcdefghijklmnopqrstuv' as ChannelId;
    const chips = labels(
      base({
        mode: 'trending',
        channelFilter: id,
        availableChannels: [{ id, title: 'Mi Canal' }],
      })
    );
    expect(chips).toContain('Canal: Mi Canal');
  });

  it('shows a topic chip only in the channels view', () => {
    expect(keys(base({ view: 'videos', topicId: '/m/04rlf' }))).not.toContain('topic');
    expect(labels(base({ view: 'channels', mode: 'channels', topicId: '/m/04rlf' }))).toContain(
      'Tema: Música'
    );
  });

  it('accumulates several active filters', () => {
    const chips = keys(
      base({ mode: 'search', region: 'US' as Region, datePreset: 'week', videoDuration: 'short' })
    );
    expect(chips).toEqual(['region', 'date', 'duration']);
  });
});

describe('filterEditOptions', () => {
  it('returns the duration buckets', () => {
    expect(filterEditOptions('duration', []).map((o) => o.value)).toEqual([
      'any',
      'short',
      'medium',
      'long',
    ]);
  });

  it('omits the custom preset from the inline date options', () => {
    const values = filterEditOptions('date', []).map((o) => o.value);
    expect(values).toContain('month');
    expect(values).not.toContain('custom');
  });

  it('builds channel options with an "all channels" reset first', () => {
    const id = 'UCabcdefghijklmnopqrstuv' as ChannelId;
    const opts = filterEditOptions('channelFilter', [{ id, title: 'Mi Canal' }]);
    expect(opts[0]).toEqual({ value: '', label: 'Todos los canales' });
    expect(opts[1]).toEqual({ value: id, label: 'Mi Canal' });
  });

  it('returns no options for the free-form channel-id chip', () => {
    expect(filterEditOptions('channelId', [])).toEqual([]);
  });
});

