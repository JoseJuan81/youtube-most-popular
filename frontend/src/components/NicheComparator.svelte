<script lang="ts">
  import NicheColumn from './NicheColumn.svelte';
  import { api, ApiError } from '$lib/api';
  import type { Language, NicheScore, Region } from '$lib/types';
  import { Plus, X } from '@lucide/svelte';
  interface Props { region: Region | ''; language: Language }
  const p: Props = $props();
  type Result = { query: string; data?: NicheScore; loading: boolean; error?: string };
  let input = $state(''); let results = $state<Result[]>([]); let validation = $state('');
  const load = async (query: string) => { const index = results.findIndex((item) => item.query === query); if (index < 0) return; results[index] = { query, loading: true }; try { const data = await api.niches.score({ q: query, region: p.region, language: p.language }); results[index] = { query, data, loading: false }; } catch (e) { results[index] = { query, loading: false, error: e instanceof ApiError ? e.message : 'Error inesperado. Inténtalo de nuevo.' }; } };
  const add = () => { const query = input.trim(); validation = ''; if (!query) return; if (results.length >= 3) { validation = 'Puedes comparar un máximo de 3 nichos.'; return; } if (results.some((item) => item.query.toLocaleLowerCase() === query.toLocaleLowerCase())) { validation = 'Este nicho ya está en la comparación.'; return; } results = [...results, { query, loading: true }]; input = ''; void load(query); };
  const remove = (query: string) => { results = results.filter((item) => item.query !== query); validation = ''; };
</script>
<section class="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
  <div class="max-w-2xl"><p class="text-sm font-semibold text-apple-accent">Decide con señales, no con intuición</p><h1 class="mt-1 text-3xl font-semibold tracking-tight text-apple-text">Compara oportunidades de nicho</h1><p class="mt-2 text-apple-text-2">Añade entre 2 y 3 consultas. Evaluaremos demanda, competencia y potencial de monetización en paralelo.</p></div>
  <form class="mt-6" onsubmit={(e) => { e.preventDefault(); add(); }}>
    <label for="niche-query" class="text-sm font-medium text-apple-text">Nuevo nicho</label>
    <div class="mt-2 flex max-w-2xl items-center gap-2 rounded-apple border border-apple-border bg-apple-surface p-2 shadow-apple-sm focus-within:ring-2 focus-within:ring-apple-accent">
      <div class="flex min-w-0 flex-1 flex-wrap items-center gap-2">{#each results as result (result.query)}<span class="inline-flex max-w-full items-center gap-1 rounded-full bg-apple-bg px-3 py-1.5 text-sm"><span class="truncate">{result.query}</span><button type="button" onclick={() => remove(result.query)} aria-label={`Quitar ${result.query}`} class="outline-none focus-visible:ring-0 focus-visible:ring-offset-0"><X size={14} /></button></span>{/each}<input id="niche-query" class="min-w-32 flex-1 bg-transparent px-2 py-2 text-sm outline-none focus-visible:ring-0 focus-visible:ring-offset-0" bind:value={input} disabled={results.length >= 3} placeholder={results.length ? 'Añade otro nicho…' : 'Ej. recetas altas en proteína'} onkeydown={(e) => { if (e.key === 'Backspace' && !input && results.length) remove(results.at(-1)!.query); }} /></div>
      <button type="submit" disabled={!input.trim() || results.length >= 3} class="inline-flex min-h-11 shrink-0 items-center gap-2 rounded-apple bg-apple-accent px-4 text-sm font-semibold text-white outline-none focus-visible:ring-0 focus-visible:ring-offset-0 disabled:cursor-not-allowed disabled:opacity-50"><Plus size={17} /> <span class="hidden sm:inline">Añadir</span></button>
    </div>
    <div class="mt-2 flex max-w-2xl justify-between text-xs"><p class="text-red-600" role="alert">{validation}</p><p class="ml-auto text-apple-text-2">{results.length}/3 nichos</p></div>
  </form>
  {#if results.length === 0}<div class="mt-10 rounded-apple-lg border border-dashed border-apple-border p-8 text-center"><h2 class="font-semibold">Empieza con una hipótesis</h2><p class="mx-auto mt-2 max-w-md text-sm text-apple-text-2">Escribe una consulta concreta y pulsa Enter. Añade una segunda para descubrir cuál ofrece mejor oportunidad.</p></div>{:else}<div class="mt-8 grid gap-5 md:grid-cols-2 xl:grid-cols-3" aria-live="polite">{#each results as result (result.query)}<NicheColumn query={result.query} data={result.data} loading={result.loading} error={result.error} onRemove={() => remove(result.query)} onRetry={() => void load(result.query)} />{/each}</div>{/if}
</section>
