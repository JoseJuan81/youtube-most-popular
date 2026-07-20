<script lang="ts">
  import type { Video } from '$lib/types';
  import VideoCard from './VideoCard.svelte';
  import SkeletonCard from './SkeletonCard.svelte';
  import EmptyState from './EmptyState.svelte';

  interface Props {
    videos: readonly Video[];
    loading: boolean;
    page: number;
    pageSize: number;
  }

  const { videos, loading, page, pageSize }: Props = $props();

  // Global rank = (page - 1) * pageSize + index + 1
  const rankFor = (i: number) => (page - 1) * pageSize + i + 1;
</script>

<section class="mx-auto max-w-7xl px-4 py-6 sm:px-8">
  {#if loading}
    <div
      class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
      aria-busy="true"
      aria-label="Cargando videos"
    >
      {#each Array(8) as _, i (i)}
        <SkeletonCard />
      {/each}
    </div>
  {:else if videos.length === 0}
    <EmptyState />
  {:else}
    <div class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {#each videos as video, i (video.id)}
        <VideoCard {video} rank={rankFor(i)} />
      {/each}
    </div>
  {/if}
</section>
