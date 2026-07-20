<script lang="ts">
  import type { Channel } from '$lib/types';
  import ChannelCard from './ChannelCard.svelte';
  import EmptyState from './EmptyState.svelte';
  interface Props { channels: readonly Channel[]; loading: boolean }
  const { channels, loading }: Props = $props();
</script>
<section class="mx-auto max-w-7xl px-4 py-6 sm:px-8">
  {#if loading}<div class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4" aria-busy="true">{#each Array(8) as _, i (i)}<div class="h-40 animate-pulse rounded-apple bg-apple-surface"></div>{/each}</div>
  {:else if channels.length === 0}<EmptyState />
  {:else}<div class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{#each channels as channel (channel.id)}<ChannelCard {channel} />{/each}</div>{/if}
</section>
