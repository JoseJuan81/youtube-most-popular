<script lang="ts">
  import type { Video } from '$lib/types';
  import { videoUrl } from '$lib/types';
  import { formatPublishedAt, formatViews } from '$lib/format';
  import { Eye } from '@lucide/svelte';

  interface Props {
    video: Video;
    rank?: number;
  }

  const { video, rank }: Props = $props();
</script>

<article
  class="group relative flex flex-col overflow-hidden rounded-apple-lg bg-apple-surface shadow-apple-sm ring-1 ring-apple-border transition-all duration-250 ease-apple hover:-translate-y-0.5 hover:shadow-apple-lg focus-within:ring-2 focus-within:ring-apple-accent"
>
  <a
    href={videoUrl(video.id)}
    target="_blank"
    rel="noopener noreferrer"
    class="block focus:outline-none"
    aria-label={`${video.title} — ${formatViews(video.view_count)} visualizaciones`}
  >
    <div class="relative aspect-video overflow-hidden bg-apple-bg">
      <img
        src={video.thumbnail.url}
        alt=""
        loading="lazy"
        decoding="async"
        width={video.thumbnail.width}
        height={video.thumbnail.height}
        class="h-full w-full object-cover transition-transform duration-350 ease-apple group-hover:scale-[1.03]"
      />
      {#if rank !== undefined}
        <span
          class="absolute left-3 top-3 inline-flex h-7 w-7 items-center justify-center rounded-full bg-black/70 text-xs font-semibold text-white tabular-nums backdrop-blur-sm"
          aria-label={`Posición ${rank}`}
        >
          {rank}
        </span>
      {/if}
    </div>
    <div class="flex flex-col gap-1.5 p-4">
      <h3 class="line-clamp-2 text-base font-medium leading-snug text-apple-text">
        {video.title}
      </h3>
      <p class="text-sm text-apple-text-2">{video.channel_title}</p>
      <div class="mt-1 flex items-center gap-3 text-xs text-apple-text-2">
        <span class="inline-flex items-center gap-1">
          <Eye size={14} aria-hidden="true" />
          {formatViews(video.view_count)}
        </span>
        <span aria-hidden="true">·</span>
        <time datetime={video.published_at} title={video.published_at}>
          {formatPublishedAt(video.published_at)}
        </time>
      </div>
    </div>
  </a>
</article>
