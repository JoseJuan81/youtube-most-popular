<script lang="ts">
  import type { Channel } from '$lib/types';
  import { Search } from '@lucide/svelte';
  import ChannelCard from './ChannelCard.svelte';
  import EmptyState from './EmptyState.svelte';
  interface Props { channels: readonly Channel[]; loading: boolean; needsQuery?: boolean }
  const { channels, loading, needsQuery = false }: Props = $props();
</script>
<section class="mx-auto max-w-7xl px-4 py-6 sm:px-8">
  {#if needsQuery}
    <div class="flex flex-col items-center gap-4 py-16 text-center" aria-live="polite">
      <div class="flex h-16 w-16 items-center justify-center rounded-full bg-apple-border/50 text-apple-text-2">
        <Search size={28} aria-hidden="true" />
      </div>
      <h2 class="text-2xl font-semibold tracking-tight text-apple-text">Busca canales</h2>
      <p class="max-w-md text-base text-apple-text-2">Escribe un tema o nombre de creador en el buscador para encontrar canales.</p>
    </div>
  {:else if loading}<div class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4" aria-busy="true">{#each Array(8) as _, i (i)}<div class="h-40 animate-pulse rounded-apple bg-apple-surface"></div>{/each}</div>
  {:else if channels.length === 0}<EmptyState />
  {:else}<div class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{#each channels as channel (channel.id)}<ChannelCard {channel} />{/each}</div>{/if}
</section>
