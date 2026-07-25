<script lang="ts">
  import { ChevronDown, X } from '@lucide/svelte';
  import { computeActiveFilterChips, type ActiveFilterField } from '$lib/activeFilters';
  import type { ChannelId, DatePreset, Language, Region, SortBy, VideoDuration, VideoFormat } from '$lib/types';
  import type { AppView } from './Header.svelte';
  import type { AvailableChannel } from '$stores/videos';
  import { videosStore as store } from '$stores/videos';

  interface Props {
    view: AppView;
    availableChannels: AvailableChannel[];
    onOpenDrawer: () => void;
  }
  const p: Props = $props();

  let openField = $state<ActiveFilterField | null>(null);
  const toggle = (field: ActiveFilterField) => { openField = openField === field ? null : field; };

  const chips = $derived(computeActiveFilterChips(store.state, p.view, p.availableChannels));

  const applyField = (field: ActiveFilterField, value: string) => {
    switch (field) {
      case 'region': store.setRegionLanguage(value as Region | '', store.state.language); break;
      case 'language': store.setRegionLanguage(store.state.region, value as Language); break;
      case 'sort': store.setSortBy(value as SortBy); break;
      case 'date': store.setDatePreset(value as DatePreset); break;
      case 'duration': store.setVideoDuration(value as VideoDuration); break;
      case 'format': store.setVideoFormat(value as VideoFormat); break;
      case 'category': store.setCategory(value); break;
      case 'views': store.setViewMin(value ? Number(value) : null); break;
      case 'channelSize': store.setChannelSize(value); break;
      case 'channel': store.setChannelFilter((value || null) as ChannelId | null); break;
      case 'topic': store.setTopicId(value); break;
    }
    void store.applyFilters();
    openField = null;
  };

  const removeField = (field: ActiveFilterField) => {
    switch (field) {
      case 'region': store.setRegionLanguage('', store.state.language); break;
      case 'language': store.setRegionLanguage(store.state.region, 'es' as Language); break;
      case 'sort': store.setSortBy('published_desc'); break;
      case 'date': store.setDatePreset('any'); break;
      case 'duration': store.setVideoDuration('any'); break;
      case 'format': store.setVideoFormat('any'); break;
      case 'category': store.setCategory(''); break;
      case 'views': store.setViewMin(null); break;
      case 'channelSize': store.setChannelSize(''); break;
      case 'channel': store.setChannelFilter(null); break;
      case 'channelId': store.setChannelId(null); break;
      case 'topic': store.setTopicId(''); break;
    }
    void store.applyFilters();
    openField = null;
  };

  const onWindowClick = (e: MouseEvent) => {
    if (openField && !(e.target as HTMLElement).closest('[data-chip]')) openField = null;
  };
  const onWindowKey = (e: KeyboardEvent) => {
    if (e.key === 'Escape') openField = null;
  };
</script>

<svelte:window onclick={onWindowClick} onkeydown={onWindowKey} />

{#if chips.length}
  <div class="mx-auto flex max-w-7xl flex-wrap gap-2 px-4 pb-3 sm:px-8">
    {#each chips as chip (chip.field)}
      <div class="relative" data-chip>
        <span
          class="inline-flex items-center gap-1 rounded-full border border-apple-border bg-apple-surface py-1 pl-3 pr-1 text-xs font-medium text-apple-text shadow-apple-sm"
        >
          <button
            type="button"
            class="flex items-center gap-1 focus:outline-none"
            onclick={() => (chip.options ? toggle(chip.field) : p.onOpenDrawer())}
          >
            {chip.label}
            {#if chip.options}
              <ChevronDown size={12} class={openField === chip.field ? 'rotate-180 transition-transform' : 'transition-transform'} />
            {/if}
          </button>
          <button
            type="button"
            aria-label={`Quitar filtro ${chip.label}`}
            class="rounded-full p-1 text-apple-text-2 hover:bg-apple-bg hover:text-apple-text focus:outline-none"
            onclick={() => removeField(chip.field)}
          >
            <X size={12} />
          </button>
        </span>

        {#if chip.options && openField === chip.field}
          <div
            class="absolute left-0 top-full z-30 mt-1 max-h-64 w-48 overflow-y-auto rounded-apple border border-apple-border bg-apple-surface py-1 shadow-apple-lg"
            role="listbox"
          >
            {#each chip.options as o (o.value)}
              <button
                type="button"
                class="block w-full px-3 py-1.5 text-left text-xs text-apple-text hover:bg-apple-bg focus:outline-none"
                onclick={() => applyField(chip.field, o.value)}
              >
                {o.label}
              </button>
            {/each}
          </div>
        {/if}
      </div>
    {/each}
  </div>
{/if}
