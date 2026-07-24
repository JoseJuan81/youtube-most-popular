<script lang="ts">
  import { X } from '@lucide/svelte';
  import type { ChannelId, DatePreset, Language, Region, SortBy, VideoDuration } from '$lib/types';
  import { SORT_OPTIONS, TOPIC_OPTIONS } from '$lib/types';
  import type { AvailableChannel, Mode } from '$stores/videos';
  import { videosStore } from '$stores/videos';
  import VideoFilters from './VideoFilters.svelte';

  interface Props {
    open: boolean;
    region: Region | '';
    language: Language;
    sortBy: SortBy;
    channelFilter: ChannelId | null;
    channelId: ChannelId | null;
    videoDuration: VideoDuration;
    topicId: string;
    datePreset: DatePreset;
    customAfter?: string;
    customBefore?: string;
    mode: Mode;
    view: 'videos' | 'channels' | 'niches';
    availableChannels: AvailableChannel[];
    onClose: () => void;
    onRegionChange: (next: Region | '') => void;
    onLanguageChange: (next: Language) => void;
    onSortChange: (next: SortBy) => void;
    onChannelChange: (next: ChannelId | null) => void;
    onChannelIdChange: (next: ChannelId | null) => void;
    onVideoDurationChange: (next: VideoDuration) => void;
    onTopicChange: (next: string) => void;
    onDateChange: (preset: DatePreset, after?: string, before?: string) => void;
    onReset: () => void;
  }

  const p: Props = $props();

  const REGIONS = [
    { code: '', label: 'Global' },
    { code: 'ES', label: 'España' },
    { code: 'US', label: 'Estados Unidos' },
    { code: 'MX', label: 'México' },
  ] as { code: Region | ''; label: string }[];

  const LANGUAGES = [
    { code: 'es', label: 'Español' },
    { code: 'en', label: 'English' },
  ] as { code: Language; label: string }[];

  const close = () => p.onClose();

  const onBackdropClick = (e: MouseEvent) => {
    if (e.target === e.currentTarget) close();
  };

  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Escape') close();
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
              value={p.topicId}
              onchange={(e) => p.onTopicChange(e.currentTarget.value)}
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
              value={p.region}
              onchange={(e) => p.onRegionChange(e.currentTarget.value as Region | '')}
            >
              {#each REGIONS as r}
                <option value={r.code}>{r.label}</option>
              {/each}
            </select>
          </label>
          <label class="block text-xs text-apple-text-2">
            Idioma
            <select
              class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
              value={p.language}
              onchange={(e) => p.onLanguageChange(e.currentTarget.value as Language)}
            >
              {#each LANGUAGES as l}
                <option value={l.code}>{l.label}</option>
              {/each}
            </select>
          </label>
          <label class="block text-xs text-apple-text-2">
            Orden
            <select
              class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
              value={p.sortBy}
              onchange={(e) => p.onSortChange(e.currentTarget.value as SortBy)}
            >
              {#each SORT_OPTIONS as o}
                <option value={o.value}>{o.label}</option>
              {/each}
            </select>
          </label>
          {#if p.mode === 'trending'}
              <label class="block text-xs text-apple-text-2">
                Canal
                <select
                  class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
                  value={p.channelFilter ?? ''}
                  onchange={(e) => p.onChannelChange((e.currentTarget.value || null) as ChannelId | null)}
                >
                  <option value="">Todos los canales</option>
                  {#each p.availableChannels as ch}
                    <option value={ch.id}>{ch.title}</option>
                  {/each}
                </select>
              </label>
            {/if}
        </section>

        {#if (p.view as string) !== 'channels'}
          <VideoFilters />
        {/if}
      {/if}
    </div>

    <footer class="flex items-center justify-between gap-3 border-t border-apple-border bg-apple-bg/60 px-5 py-3">
      <button
        class="min-h-10 rounded-apple px-3 text-sm font-medium text-apple-text-2 hover:text-apple-text focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
        onclick={p.onReset}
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
