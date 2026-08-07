<script lang="ts">
  import { X } from '@lucide/svelte';
  import type { ChannelId, DatePreset, Language, Region, SortBy, VideoDuration } from '$lib/types';
  import { LANGUAGE_OPTIONS, REGION_OPTIONS, SORT_OPTIONS, TOPIC_OPTIONS } from '$lib/types';
  import type { AvailableChannel, Mode } from '$stores/videos';
  import { videosStore } from '$stores/videos';
  import VideoFilters from './VideoFilters.svelte';

  // The drawer reads from `draft*` props (a snapshot of `state.draft`) and
  // dispatches through `onDraft*Change` setters that only mutate the draft.
  // "Aplicar" invokes `onApply`, which commits the draft to `state` and calls
  // `load()` exactly once. "Limpiar todo" invokes `onResetDraft`, which resets
  // the draft in-place (no API call).
  interface Props {
    open: boolean;
    draftRegion: Region | '';
    draftLanguage: Language;
    draftSortBy: SortBy;
    draftChannelFilter: ChannelId | null;
    draftChannelId: ChannelId | null;
    draftVideoDuration: VideoDuration;
    draftTopicId: string;
    draftDatePreset: DatePreset;
    draftCustomAfter?: string;
    draftCustomBefore?: string;
    mode: Mode;
    view: 'videos' | 'channels' | 'niches';
    availableChannels: AvailableChannel[];
    onClose: () => void;
    onDraftRegionChange: (next: Region | '') => void;
    onDraftLanguageChange: (next: Language) => void;
    onDraftSortChange: (next: SortBy) => void;
    onDraftChannelChange: (next: ChannelId | null) => void;
    onDraftChannelIdChange: (next: ChannelId | null) => void;
    onDraftVideoDurationChange: (next: VideoDuration) => void;
    onDraftTopicChange: (next: string) => void;
    onDraftDateChange: (preset: DatePreset, after?: string, before?: string) => void;
    onApply: () => void;
    onResetDraft: () => void;
  }

  const p: Props = $props();

  const REGIONS = REGION_OPTIONS;
  const LANGUAGES = LANGUAGE_OPTIONS;

  const close = () => p.onClose();

  const onBackdropClick = (e: MouseEvent) => {
    if (e.target === e.currentTarget) close();
  };

  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Escape') close();
  };

  const apply = () => {
    void p.onApply();
    close();
  };
</script>

<svelte:window onkeydown={onKey} />

{#if p.open}
  <div
    class="fixed inset-0 z-30 bg-black/40 backdrop-blur-sm"
    onclick={onBackdropClick}
    role="presentation"
  ></div>

  <div
    class="fixed right-0 top-0 z-40 flex h-full w-full max-w-sm flex-col bg-apple-surface shadow-2xl ring-1 ring-apple-border"
    role="dialog"
    aria-modal="true"
    aria-label="Filtros"
  >
    <header class="flex items-center justify-between border-b border-apple-border px-5 py-4">
      <h2 class="text-base font-semibold text-apple-text">Filtros</h2>
      <button
        class="inline-flex h-9 w-9 items-center justify-center rounded-full text-apple-text-2 hover:bg-apple-bg focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
        onclick={close}
        aria-label="Cerrar filtros"
      >
        <X size={18} />
      </button>
    </header>

    <div class="flex-1 space-y-6 overflow-y-auto px-5 py-5">
      {#if p.view === 'channels'}
        <section class="space-y-4">
          <h3 class="text-xs font-semibold uppercase tracking-wide text-apple-text-2">Canales</h3>
          <label class="block text-xs text-apple-text-2">
            Tema
            <select
              class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
              value={p.draftTopicId}
              onchange={(e) => p.onDraftTopicChange(e.currentTarget.value)}
            >
              {#each TOPIC_OPTIONS as o}
                <option value={o.value}>{o.label}</option>
              {/each}
            </select>
          </label>
        </section>
      {:else}
        <section class="space-y-4">
          <h3 class="text-xs font-semibold uppercase tracking-wide text-apple-text-2">General</h3>
          <label class="block text-xs text-apple-text-2">
            Región
            <select
              class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
              value={p.draftRegion}
              onchange={(e) => p.onDraftRegionChange(e.currentTarget.value as Region | '')}
            >
              {#each REGION_OPTIONS as r}
                <option value={r.value}>{r.label}</option>
              {/each}
            </select>
          </label>
          <label class="block text-xs text-apple-text-2">
            Idioma
            <select
              class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
              value={p.draftLanguage}
              onchange={(e) => p.onDraftLanguageChange(e.currentTarget.value as Language)}
            >
              {#each LANGUAGE_OPTIONS as l}
                <option value={l.value}>{l.label}</option>
              {/each}
            </select>
          </label>
          <label class="block text-xs text-apple-text-2">
            Orden
            <select
              class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
              value={p.draftSortBy}
              onchange={(e) => p.onDraftSortChange(e.currentTarget.value as SortBy)}
            >
              {#each SORT_OPTIONS as o}
                <option value={o.value}>{o.label}</option>
              {/each}
            </select>
          </label>
        </section>

        {#if (p.view as string) !== 'channels'}
          <VideoFilters />
        {/if}
      {/if}
    </div>

    <footer class="flex items-center justify-between gap-3 border-t border-apple-border bg-apple-bg/60 px-5 py-3">
      <button
        class="min-h-10 rounded-apple px-3 text-sm font-medium text-apple-text-2 hover:text-apple-text focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
        onclick={p.onResetDraft}
        type="button"
      >
        Limpiar todo
      </button>
      <button
        class="min-h-10 rounded-apple bg-apple-accent px-4 text-sm font-medium text-white shadow-apple-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
        onclick={() => { void videosStore.applyFilters(); close(); }}
        type="button"
      >
        Aplicar
      </button>
    </footer>
  </div>
{/if}