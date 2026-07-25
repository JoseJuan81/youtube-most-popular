<script lang="ts">
  import type { NicheScore, NicheVerdict } from '$lib/types';
  import { channelUrl } from '$lib/types';
  import { formatViews } from '$lib/format';
  import { AlertCircle, RotateCw, X } from '@lucide/svelte';
  interface Props { query: string; data?: NicheScore; loading: boolean; error?: string; onRemove: () => void; onRetry: () => void }
  const p: Props = $props();
  const verdictLabel: Record<NicheVerdict, string> = { EXPLOITABLE: 'Explotable', PROMISING: 'Prometedor', CROWDED: 'Competido', DEAD: 'Sin oportunidad' };
  const verdictClass: Record<NicheVerdict, string> = { EXPLOITABLE: 'text-green-600 bg-green-500/10', PROMISING: 'text-yellow-600 bg-yellow-500/10', CROWDED: 'text-orange-600 bg-orange-500/10', DEAD: 'text-red-600 bg-red-500/10' };
  const metrics = $derived(p.data ? [
    ['Demanda', p.data.components.demand], ['Debilidad de oferta', p.data.components.supply_weakness],
    ['Potencial de monetización', p.data.components.monetization_potential],
  ] as const : []);
  const channelName = (c: NicheScore['top_channels'][number]) => c.title ?? c.channel_title ?? 'Canal';
  const channelId = (c: NicheScore['top_channels'][number]) => c.id ?? c.channel_id;
  const channelVideoCount = (c: NicheScore['top_channels'][number]) => c.video_count_in_results ?? c.video_count ?? null;
</script>
<article class="min-w-0 rounded-apple-lg border border-apple-border bg-apple-surface p-5 shadow-apple-sm" aria-busy={p.loading}>
  <header class="flex items-start justify-between gap-3">
    <div><p class="text-xs font-medium uppercase tracking-wide text-apple-text-2">Nicho</p><h2 class="mt-1 break-words text-xl font-semibold text-apple-text">{p.query}</h2></div>
    <button class="rounded-full p-2 text-apple-text-2 hover:bg-apple-bg focus-visible:outline focus-visible:outline-2 focus-visible:outline-apple-accent" onclick={p.onRemove} aria-label={`Quitar ${p.query}`}><X size={18} /></button>
  </header>
  {#if p.loading}
    <div class="mt-6 space-y-4"><div class="h-20 animate-pulse rounded-apple bg-apple-bg"></div>{#each Array(5) as _, i (i)}<div class="h-8 animate-pulse rounded-apple bg-apple-bg"></div>{/each}</div>
  {:else if p.error}
    <div class="mt-8 rounded-apple bg-red-500/10 p-4 text-sm text-red-600" role="alert"><AlertCircle class="mb-2" size={22} /><p>No pudimos analizar este nicho.</p><p class="mt-1 text-xs">{p.error}</p><button class="mt-4 inline-flex items-center gap-2 rounded-apple border border-current px-3 py-2 font-medium" onclick={p.onRetry}><RotateCw size={15} />Reintentar</button></div>
  {:else if p.data}
    <div class="mt-5 flex items-end gap-3"><strong class="text-5xl font-semibold tabular-nums text-apple-text">{Math.round(p.data.score)}</strong><span class="mb-1 text-sm text-apple-text-2">/ 100</span></div>
    <span class={`mt-3 inline-flex rounded-full px-3 py-1 text-sm font-semibold ${verdictClass[p.data.verdict]}`}>{verdictLabel[p.data.verdict]}</span>
    <div class="mt-6 space-y-4">{#each metrics as metric}<div><div class="mb-1 flex justify-between text-sm"><span>{metric[0]}</span><span class="tabular-nums text-apple-text-2">{Math.round(metric[1])}/100</span></div><div class="h-2 overflow-hidden rounded-full bg-apple-bg" role="meter" aria-label={metric[0]} aria-valuenow={metric[1]} aria-valuemin="0" aria-valuemax="100"><div class="h-full rounded-full bg-apple-accent" style={`width: ${Math.max(0, Math.min(100, metric[1]))}%`}></div></div></div>{/each}</div>
    <dl class="mt-6 grid grid-cols-2 gap-3"><div class="rounded-apple bg-apple-bg p-3"><dt class="text-xs text-apple-text-2">Vistas medianas/día</dt><dd class="mt-1 font-semibold tabular-nums">{formatViews(p.data.top_video_stats.median_views_per_day)}</dd></div><div class="rounded-apple bg-apple-bg p-3"><dt class="text-xs text-apple-text-2">Antigüedad mediana</dt><dd class="mt-1 font-semibold tabular-nums">{Math.round(p.data.top_video_stats.median_age_days)} días</dd></div></dl>
    <section class="mt-6"><h3 class="text-sm font-semibold">Canales líderes</h3><ol class="mt-2 divide-y divide-apple-border">{#each p.data.top_channels.slice(0, 5) as channel, i}<li class="flex items-center gap-2 py-2 text-sm"><span class="w-5 text-apple-text-2">{i + 1}</span><div class="min-w-0 flex-1">{#if channelId(channel)}<a class="block truncate font-medium hover:underline" href={channelUrl(channelId(channel)!)} target="_blank" rel="noreferrer">{channelName(channel)}</a>{:else}<span class="block truncate font-medium">{channelName(channel)}</span>{/if}<span class="text-xs text-apple-text-2">{channel.subscriber_count === null ? 'Suscriptores ocultos' : `${formatViews(channel.subscriber_count)} suscriptores`} · {channelVideoCount(channel) === null ? '—' : `${formatViews(channelVideoCount(channel)!)} vídeos`}</span></div></li>{/each}</ol></section>
    <p class="mt-6 border-t border-apple-border pt-4 text-sm leading-relaxed text-apple-text-2">{p.data.explanation}</p>
  {/if}
</article>
