<script lang="ts">
  import { Tv } from '@lucide/svelte';
  import type { ChannelId } from '$lib/types';
  import type { AvailableChannel } from '$stores/videos';

  // The chip list renders the unique channels derived from the current page's
  // videos (`videosStore.availableChannels`). Clicking a chip narrows the view
  // to that channel via `setChannelFilter`. Clicking the active chip clears
  // the filter.
  //
  // If `channels` is empty (e.g. a search returned no rows) the row stays
  // hidden — there's nothing useful to show. If there IS an active channel
  // that no longer appears in the page list, we render it as a single
  // removable chip so the user can still drop the filter without opening
  // the drawer.
  interface Props {
    channels: AvailableChannel[];
    activeId: ChannelId | null;
    onSelect: (next: ChannelId | null) => void;
  }

  const p: Props = $props();

  const activeInList = $derived(
    p.activeId !== null && p.channels.some((c) => c.id === p.activeId)
  );
  const orphanActive = $derived.by<AvailableChannel | null>(() => {
    if (p.activeId === null || activeInList) return null;
    const found = p.channels.find((c) => c.id === p.activeId);
    if (found) return found;
    return { id: p.activeId, title: 'Canal seleccionado' };
  });
  const ordered = $derived.by<AvailableChannel[]>(() => {
    if (orphanActive) return [orphanActive, ...p.channels];
    return p.channels;
  });

  const toggle = (id: ChannelId): void => {
    p.onSelect(p.activeId === id ? null : id);
  };
</script>

{#if ordered.length > 0}
  <div class="mx-auto max-w-7xl px-4 pt-3 sm:px-8">
    <div
      class="flex flex-wrap items-center gap-2"
      role="group"
      aria-label="Filtrar por canal"
    >
      <span
        class="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-apple-text-2"
      >
        <Tv size={14} aria-hidden="true" />
        Canales
      </span>
      {#each ordered as channel (channel.id)}
        {@const isActive = p.activeId === channel.id}
        <button
          type="button"
          onclick={() => toggle(channel.id)}
          aria-pressed={isActive}
          class={`inline-flex max-w-[200px] items-center rounded-full px-3 py-1.5 text-sm font-medium shadow-apple-sm transition focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent ${
            isActive
              ? 'border border-apple-accent bg-apple-accent text-white'
              : 'border border-apple-border bg-apple-surface text-apple-text hover:border-apple-text-2'
          }`}
        >
          <span class="truncate">{channel.title}</span>
        </button>
      {/each}
    </div>
  </div>
{/if}
