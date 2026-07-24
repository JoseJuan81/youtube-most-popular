<script lang="ts">
  import type { Video } from '$lib/types';
  import { channelUrl, videoUrl } from '$lib/types';
  import { formatPublishedAt, formatViews } from '$lib/format';
  import { Eye, Gauge, Users, Zap } from '@lucide/svelte';

  interface Props {
    video: Video;
    rank?: number;
  }

  const { video, rank }: Props = $props();
  const duration = $derived(video.duration_seconds === undefined ? '' : `${Math.floor(video.duration_seconds / 60)}:${String(video.duration_seconds % 60).padStart(2, '0')}`);
  const viewsPerDay = $derived(Math.round(video.view_count / Math.max(1, (Date.now() - Date.parse(video.published_at)) / 86_400_000)));
  const vps = $derived(video.views_per_subscriber ?? null);
  const vpsLabel = $derived(vps === null ? '' : `${vps >= 10 ? Math.round(vps) : vps.toFixed(1)}×/sub`);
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
      {#if video.is_outlier}
        <span
          class="absolute right-3 top-3 inline-flex items-center gap-1 rounded-full bg-apple-accent/90 px-2 py-0.5 text-xs font-semibold text-white shadow-apple-sm backdrop-blur-sm"
          title="Muchas vistas para el tamaño del canal: formato con alto potencial replicable"
          aria-label="Video outlier: alto potencial replicable"
        >
          <Zap size={12} aria-hidden="true" /> Outlier
        </span>
      {/if}
      {#if duration}<span class="absolute bottom-2 right-2 rounded bg-black/75 px-1.5 py-0.5 text-xs font-medium tabular-nums text-white" aria-label={`Duración ${duration}`}>{duration}</span>{/if}
    </div>
    <h3 class="line-clamp-2 px-4 pt-4 text-base font-medium leading-snug text-apple-text">
      {video.title}
    </h3>
  </a>

  <div class="flex flex-col gap-1.5 px-4 pb-4">
    <a
      href={channelUrl(video.channel_id)}
      target="_blank"
      rel="noopener noreferrer"
      class="line-clamp-1 w-fit text-sm text-apple-text-2 hover:text-apple-text hover:underline focus:outline-none focus-visible:underline"
      aria-label={`Abrir canal ${video.channel_title} en YouTube`}
    >
      {video.channel_title}
    </a>

    <div class="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-apple-text-2">
      <span class="inline-flex items-center gap-1"><Eye size={14} aria-hidden="true" />{formatViews(video.view_count)}</span>
      <span class="inline-flex items-center gap-1" title="Velocidad aproximada desde la publicación"><Gauge size={14} aria-hidden="true" />{formatViews(viewsPerDay)}/día</span>
      {#if vpsLabel}<span class="inline-flex items-center gap-1" class:text-apple-accent={video.is_outlier} class:font-semibold={video.is_outlier} title="Vistas por suscriptor del canal (señal de replicabilidad)"><Zap size={14} aria-hidden="true" />{vpsLabel}</span>{/if}
      {#if video.channel_subscriber_count != null}<span class="inline-flex items-center gap-1" title="Suscriptores del canal"><Users size={14} aria-hidden="true" />{formatViews(video.channel_subscriber_count)}</span>{/if}
      <time datetime={video.published_at} title={video.published_at}>{formatPublishedAt(video.published_at)}</time>
    </div>
  </div>
</article>