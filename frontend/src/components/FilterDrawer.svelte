<script lang="ts">
  import { X } from '@lucide/svelte';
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

  let channelInput = $state('');
  let channelError = $state('');
  let timer: ReturnType<typeof setTimeout> | null = null;

  const submitChannel = (raw: string) => {
    const value = raw.trim();
    if (!value) {
      channelError = '';
      p.onDraftChannelIdChange(null);
      return;
    }
    if (!/^UC[A-Za-z0-9_-]{22}$/.test(value)) {
      channelError = 'ID inválido. Formato: UC seguido de 22 caracteres.';
      return;
    }
    channelError = '';
    p.onDraftChannelIdChange(value as ChannelId);
  };

  const scheduleChannel = (value: string) => {
    channelInput = value;
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => submitChannel(value), 300);
  };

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
          <section class="space-y-4 border-t border-apple-border pt-5">
            <h3 class="text-xs font-semibold uppercase tracking-wide text-apple-text-2">
              Filtrar resultados
            </h3>
            <label class="block text-xs text-apple-text-2">
              Periodo
              <select
                class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
                value={p.draftDatePreset}
                onchange={(e) => p.onDraftDateChange(e.currentTarget.value as DatePreset, p.draftCustomAfter, p.draftCustomBefore)}
              >
                {#each DATE_OPTIONS as o}
                  <option value={o.value}>{o.label}</option>
                {/each}
              </select>
            </label>

            {#if p.draftDatePreset === 'custom'}
              <div class="grid grid-cols-2 gap-3">
                <label class="block text-xs text-apple-text-2">
                  Desde
                  <input
                    type="date"
                    class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
                    value={p.draftCustomAfter ?? ''}
                    onchange={(e) => p.onDraftDateChange('custom', e.currentTarget.value, p.draftCustomBefore)}
                  />
                </label>
                <label class="block text-xs text-apple-text-2">
                  Hasta
                  <input
                    type="date"
                    class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
                    value={p.draftCustomBefore ?? ''}
                    onchange={(e) => p.onDraftDateChange('custom', p.draftCustomAfter, e.currentTarget.value)}
                  />
                </label>
              </div>
            {/if}

            <label class="block text-xs text-apple-text-2">
              Duración
              <select
                class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
                value={p.draftVideoDuration}
                onchange={(e) => p.onDraftVideoDurationChange(e.currentTarget.value as VideoDuration)}
              >
                {#each DURATION_OPTIONS as o}
                  <option value={o.value}>{o.label}</option>
                {/each}
              </select>
            </label>

            {#if p.mode === 'search'}
              <label class="block text-xs text-apple-text-2">
                ID de canal <span class="font-normal">(avanzado)</span>
                <input
                  class="mt-1 min-h-10 w-full rounded-apple border border-apple-border bg-apple-bg px-3 text-sm text-apple-text"
                  value={channelInput}
                  placeholder="UC…"
                  oninput={(e) => scheduleChannel(e.currentTarget.value)}
                />
                {#if channelError}
                  <span class="mt-1 block text-red-600" role="alert">{channelError}</span>
                {/if}
              </label>
            {/if}
          </section>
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
        onclick={apply}
        type="button"
      >
        Aplicar
      </button>
    </footer>
  </div>
{/if}