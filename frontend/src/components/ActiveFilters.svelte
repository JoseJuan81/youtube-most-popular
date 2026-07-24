<script lang="ts">
  import { Check, ChevronDown, X } from '@lucide/svelte';
  import type { ChannelId, DatePreset, Language, Region, SortBy, VideoDuration } from '$lib/types';
  import { activeFilterChips, filterEditOptions, type ActiveFilterKey } from '$lib/activeFilters';
  import type { AvailableChannel, Mode } from '$stores/videos';

  interface Props {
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
    onRegionChange: (next: Region | '') => void;
    onLanguageChange: (next: Language) => void;
    onSortChange: (next: SortBy) => void;
    onVideoDurationChange: (next: VideoDuration) => void;
    onDateChange: (preset: DatePreset, after?: string, before?: string) => void;
    onChannelIdChange: (next: ChannelId | null) => void;
    onChannelChange: (next: ChannelId | null) => void;
    onTopicChange: (next: string) => void;
    onReset: () => void;
  }

  const p: Props = $props();

  let openKey = $state<ActiveFilterKey | null>(null);

  const chips = $derived(
    activeFilterChips({
      view: p.view,
      mode: p.mode,
      region: p.region,
      language: p.language,
      sortBy: p.sortBy,
      videoDuration: p.videoDuration,
      datePreset: p.datePreset,
      channelId: p.channelId,
      channelFilter: p.channelFilter,
      topicId: p.topicId,
      availableChannels: p.availableChannels,
    })
  );

  const optionsFor = (key: ActiveFilterKey) => filterEditOptions(key, p.availableChannels);
  const isEditable = (key: ActiveFilterKey) => optionsFor(key).length > 0;

  const currentValue = (key: ActiveFilterKey): string => {
    switch (key) {
      case 'region':
        return String(p.region);
      case 'language':
        return p.language as string;
      case 'sort':
        return p.sortBy;
      case 'duration':
        return p.videoDuration;
      case 'date':
        return p.datePreset;
      case 'topic':
        return p.topicId;
      case 'channelFilter':
        return p.channelFilter ? String(p.channelFilter) : '';
      default:
        return '';
    }
  };

  const selectOption = (key: ActiveFilterKey, value: string): void => {
    switch (key) {
      case 'region':
        p.onRegionChange((value ? value : '') as Region | '');
        break;
      case 'language':
        p.onLanguageChange(value as Language);
        break;
      case 'sort':
        p.onSortChange(value as SortBy);
        break;
      case 'duration':
        p.onVideoDurationChange(value as VideoDuration);
        break;
      case 'date':
        p.onDateChange(value as DatePreset);
        break;
      case 'topic':
        p.onTopicChange(value);
        break;
      case 'channelFilter':
        p.onChannelChange((value ? value : null) as ChannelId | null);
        break;
      case 'channelId':
        break;
    }
    openKey = null;
  };

  const remove = (key: ActiveFilterKey): void => {
    switch (key) {
      case 'region':
        p.onRegionChange('');
        break;
      case 'language':
        p.onLanguageChange('es' as Language);
        break;
      case 'sort':
        p.onSortChange('published_desc');
        break;
      case 'duration':
        p.onVideoDurationChange('any');
        break;
      case 'date':
        p.onDateChange('any');
        break;
      case 'channelId':
        p.onChannelIdChange(null);
        break;
      case 'channelFilter':
        p.onChannelChange(null);
        break;
      case 'topic':
        p.onTopicChange('');
        break;
    }
    openKey = null;
  };

  const toggle = (key: ActiveFilterKey, e: MouseEvent): void => {
    e.stopPropagation();
    openKey = openKey === key ? null : key;
  };

  const onWindowKey = (e: KeyboardEvent): void => {
    if (e.key === 'Escape') openKey = null;
  };
</script>

<svelte:window onclick={() => (openKey = null)} onkeydown={onWindowKey} />

{#if chips.length > 0}
  <div class="mx-auto max-w-7xl px-4 pt-4 sm:px-8">
    <div class="flex flex-wrap items-center gap-2" aria-label="Filtros aplicados">
      {#each chips as chip (chip.key)}
        <div class="relative">
          <span
            class="inline-flex items-center rounded-full border border-apple-border bg-apple-surface text-xs font-medium text-apple-text shadow-apple-sm"
          >
            {#if isEditable(chip.key)}
              <button
                type="button"
                class="inline-flex items-center gap-1 rounded-l-full py-1 pl-2.5 pr-1.5 transition hover:bg-apple-bg focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
                onclick={(e) => toggle(chip.key, e)}
                aria-haspopup="menu"
                aria-expanded={openKey === chip.key}
              >
                {chip.label}
                <ChevronDown
                  size={13}
                  class={`text-apple-text-2 transition-transform ${openKey === chip.key ? 'rotate-180' : ''}`}
                />
              </button>
            {:else}
              <span class="py-1 pl-2.5 pr-1.5">{chip.label}</span>
            {/if}
            <button
              type="button"
              class="mr-1 inline-flex h-5 w-5 items-center justify-center rounded-full text-apple-text-2 transition hover:bg-apple-bg hover:text-apple-text focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
              onclick={(e) => {
                e.stopPropagation();
                remove(chip.key);
              }}
              aria-label={`Quitar filtro: ${chip.label}`}
            >
              <X size={13} />
            </button>
          </span>

          {#if openKey === chip.key}
            <div
              class="absolute left-0 top-full z-10 mt-1 max-h-64 min-w-44 overflow-auto rounded-apple border border-apple-border bg-apple-surface py-1 shadow-apple-lg"
            >
              {#each optionsFor(chip.key) as opt (opt.value)}
                {@const selected = currentValue(chip.key) === opt.value}
                <button
                  type="button"
                  class={`flex w-full items-center justify-between gap-3 px-3 py-2 text-left text-sm transition hover:bg-apple-bg focus:outline-none focus-visible:bg-apple-bg ${
                    selected ? 'font-semibold text-apple-accent' : 'text-apple-text'
                  }`}
                  aria-current={selected ? 'true' : undefined}
                  onclick={(e) => {
                    e.stopPropagation();
                    selectOption(chip.key, opt.value);
                  }}
                >
                  {opt.label}
                  {#if selected}
                    <Check size={15} />
                  {/if}
                </button>
              {/each}
            </div>
          {/if}
        </div>
      {/each}

      <button
        type="button"
        class="ml-1 min-h-8 rounded-apple px-2 text-xs font-medium text-apple-text-2 transition hover:text-apple-text focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
        onclick={p.onReset}
      >
        Limpiar todo
      </button>
    </div>
  </div>
{/if}
