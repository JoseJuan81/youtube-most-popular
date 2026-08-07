<script lang="ts">
  import { ChevronDown, RefreshCw, Search, SlidersHorizontal, X } from '@lucide/svelte';
  import type { ChannelId, DatePreset, Language, Region, SortBy, VideoDuration } from '$lib/types';
  import { activeFilterChips } from '$lib/activeFilters';
  import type { AvailableChannel, Mode } from '$stores/videos';
  import { videosStore } from '$stores/videos';

  export type AppView = 'videos' | 'channels' | 'niches';

  interface Props {
    region: Region | '';
    language: Language;
    sortBy: SortBy;
    channelFilter: ChannelId | null;
    channelId: ChannelId | null;
    videoDuration: VideoDuration;
    topicId: string;
    availableChannels: AvailableChannel[];
    query: string;
    mode: Mode;
    view: AppView;
    datePreset: DatePreset;
    customAfter?: string;
    customBefore?: string;
    filtersOpen: boolean;
    onFiltersOpenChange: (next: boolean) => void;
    onViewChange: (view: AppView) => void;
    onRegionChange: (next: Region | '') => void;
    onLanguageChange: (next: Language) => void;
    onSortChange: (next: SortBy) => void;
    onChannelChange: (next: ChannelId | null) => void;
    onChannelIdChange: (next: ChannelId | null) => void;
    onVideoDurationChange: (next: VideoDuration) => void;
    onTopicChange: (next: string) => void;
    onQueryChange: (next: string) => void;
    onQuerySubmit: () => void;
    onQueryClear: () => void;
    onDateChange: (preset: DatePreset, after?: string, before?: string) => void;
    onRefresh: () => void;
    refreshing: boolean;
  }

  const p: Props = $props();

  const activeFilters = $derived.by(() => {
    const s = videosStore.state;
    if (p.view === 'channels') return s.topicId ? 1 : 0;
    let n = 0;
    if (s.region) n++;
    if (s.language !== 'es') n++;
    if (s.sortBy !== 'published_desc') n++;
    if (s.dateFilter.preset !== 'any') n++;
    if (s.videoDuration !== 'any') n++;
    if (s.videoFormat !== 'any') n++;
    if (s.categoryId) n++;
    if (s.viewCountMin != null) n++;
    if (s.channelSize) n++;
    if (s.channelId) n++;
    if (s.channelFilter) n++;
    return n;
  });

  const title = $derived(
    p.view === 'niches'
      ? 'Analiza oportunidades'
      : p.view === 'channels'
        ? 'Descubre canales'
        : p.mode === 'search'
          ? 'Investiga vídeos'
          : 'Detecta señales'
  );

  const toggleFilters = () => p.onFiltersOpenChange(!p.filtersOpen);
</script>

<header class="sticky top-0 z-20 border-b border-apple-border bg-apple-bg/90 backdrop-blur-md">
  <div class="mx-auto max-w-7xl px-4 py-3 sm:px-8">
    <div class="flex items-center justify-between gap-4">
      <div class="min-w-0">
        <p class="text-xs font-semibold text-apple-accent">YouTube Strategist</p>
        <h1 class="truncate text-xl font-semibold text-apple-text">{title}</h1>
      </div>
      {#if p.view !== 'niches'}
        <button
          class="inline-flex min-h-11 items-center gap-2 rounded-apple border border-apple-border bg-apple-surface px-3 text-sm font-medium text-apple-text shadow-apple-sm disabled:opacity-50"
          onclick={p.onRefresh}
          disabled={p.refreshing}
        >
          <RefreshCw size={16} class={p.refreshing ? 'animate-spin' : ''} />
          <span class="hidden sm:inline">Actualizar</span>
        </button>
      {/if}
    </div>

    <nav
      class="mt-3 grid grid-cols-3 rounded-apple bg-apple-surface p-1 shadow-apple-sm"
      aria-label="Secciones principales"
    >
      {#each [['videos', 'Vídeos'], ['channels', 'Canales'], ['niches', 'Nichos']] as item}
        <button
          class="min-h-10 rounded-apple px-3 text-sm font-medium transition {p.view === item[0]
            ? 'bg-apple-accent text-white shadow-apple-sm'
            : 'text-apple-text-2 hover:text-apple-text'}"
          onclick={() => p.onViewChange(item[0] as AppView)}
          aria-current={p.view === item[0] ? 'page' : undefined}
        >
          {item[1]}
        </button>
      {/each}
    </nav>

    {#if p.view !== 'niches'}
      <form
        class="mt-3 flex gap-2"
        onsubmit={(e) => {
          e.preventDefault();
          p.onQuerySubmit();
        }}
      >
        <label
          class="flex min-h-11 min-w-0 flex-1 items-center rounded-apple border border-apple-border bg-apple-surface px-3 focus-within:ring-2 focus-within:ring-apple-accent"
        >
          <button
            type="submit"
            aria-label="Buscar"
            class="shrink-0 text-apple-text-2 outline-none focus-visible:ring-0 focus-visible:ring-offset-0"
          >
            <Search size={17} />
          </button>
          <span class="sr-only">
            {p.view === 'channels' ? 'Buscar canales' : 'Buscar vídeos'}
          </span>
          <input
            type="search"
            value={p.query}
            placeholder={p.view === 'channels' ? 'Busca canales o creadores…' : 'Busca una idea o tema…'}
            oninput={(e) => p.onQueryChange(e.currentTarget.value)}
            class="min-w-0 flex-1 appearance-none bg-transparent px-2 text-sm text-apple-text outline-none focus-visible:ring-0 focus-visible:ring-offset-0 [&::-webkit-search-cancel-button]:appearance-none"
          />
          {#if p.query}
            <button
              type="button"
              onclick={() => p.onQueryClear()}
              aria-label="Limpiar búsqueda"
              class="text-apple-text-2 outline-none hover:text-apple-text focus-visible:ring-0 focus-visible:ring-offset-0"
            >
              <X size={16} />
            </button>
          {/if}
        </label>

        <button
          type="button"
          class="inline-flex min-h-11 items-center gap-2 rounded-apple border border-apple-border bg-apple-surface px-3 text-sm font-medium text-apple-text shadow-apple-sm"
          onclick={toggleFilters}
          aria-expanded={p.filtersOpen}
          aria-controls="filter-drawer"
        >
          <SlidersHorizontal size={17} />
          Filtros
          {#if activeFilters}
            <span
              class="rounded-full bg-apple-accent px-1.5 text-xs font-semibold text-white tabular-nums"
            >
              {activeFilters}
            </span>
          {/if}
          <ChevronDown
            size={14}
            class={`transition-transform ${p.filtersOpen ? 'rotate-180' : ''}`}
          />
        </button>
      </form>
    {/if}
  </div>
</header>
