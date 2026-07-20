<script lang="ts">
  import type { Channel } from '$lib/types';
  import { channelExternalUrl } from '$lib/types';
  import { formatViews } from '$lib/format';
  import { ExternalLink, PlaySquare, Users } from '@lucide/svelte';
  interface Props { channel: Channel }
  const { channel }: Props = $props();
</script>
<article class="flex h-full flex-col rounded-apple-lg border border-apple-border bg-apple-surface p-5 shadow-apple-sm transition-all duration-250 hover:-translate-y-0.5 hover:shadow-apple-lg focus-within:ring-2 focus-within:ring-apple-accent">
  <div class="flex gap-4"><img src={channel.thumbnail.url} alt="" class="h-16 w-16 shrink-0 rounded-full object-cover" loading="lazy" /><div class="min-w-0"><h2 class="truncate text-base font-semibold text-apple-text">{channel.title}</h2><p class="mt-1 text-xs text-apple-text-2">Canal desde {new Date(channel.published_at).toLocaleDateString('es-ES', { year: 'numeric', month: 'short' })}</p></div></div>
  <p class="mt-4 line-clamp-2 min-h-10 text-sm leading-relaxed text-apple-text-2">{channel.description || 'Este canal no tiene descripción.'}</p>
  <dl class="mt-4 grid grid-cols-2 gap-2"><div class="rounded-apple bg-apple-bg p-3"><dt class="flex items-center gap-1 text-xs text-apple-text-2"><Users size={14} />Suscriptores</dt><dd class="mt-1 font-semibold tabular-nums">{channel.subscriber_count === null ? 'Ocultos' : formatViews(channel.subscriber_count)}</dd></div><div class="rounded-apple bg-apple-bg p-3"><dt class="flex items-center gap-1 text-xs text-apple-text-2"><PlaySquare size={14} />Vídeos</dt><dd class="mt-1 font-semibold tabular-nums">{channel.video_count === null ? '—' : formatViews(channel.video_count)}</dd></div></dl>
  <a href={channelExternalUrl(channel)} target="_blank" rel="noreferrer" class="mt-4 inline-flex min-h-11 items-center justify-center gap-2 rounded-apple border border-apple-border text-sm font-medium text-apple-text hover:border-apple-accent focus:outline-none">Ver canal en YouTube <ExternalLink size={15} /></a>
</article>
