<script lang="ts">
  import { RefreshCw } from '@lucide/svelte';
  import type { Language, Region } from '$lib/types';

  interface Props {
    region: Region;
    language: Language;
    onRegionChange: (next: Region) => void;
    onLanguageChange: (next: Language) => void;
    onRefresh: () => void;
    refreshing: boolean;
  }

  const {
    region,
    language,
    onRegionChange,
    onLanguageChange,
    onRefresh,
    refreshing,
  }: Props = $props();

  const REGIONS: { code: Region; label: string }[] = [
    { code: 'ES' as Region, label: 'España' },
    { code: 'US' as Region, label: 'Estados Unidos' },
    { code: 'MX' as Region, label: 'México' },
    { code: 'AR' as Region, label: 'Argentina' },
    { code: 'GB' as Region, label: 'Reino Unido' },
    { code: 'JP' as Region, label: 'Japón' },
  ];

  const LANGUAGES: { code: Language; label: string }[] = [
    { code: 'es' as Language, label: 'Español' },
    { code: 'en' as Language, label: 'English' },
    { code: 'ja' as Language, label: '日本語' },
  ];
</script>

<header
  class="sticky top-0 z-20 border-b border-apple-border bg-apple-bg/80 backdrop-blur-md"
>
  <div
    class="mx-auto flex max-w-7xl flex-col gap-4 px-6 py-4 sm:px-8 md:flex-row md:items-center md:justify-between"
  >
    <div>
      <h1 class="text-2xl font-semibold tracking-tight text-apple-text sm:text-3xl">
        Trending
      </h1>
      <p class="text-sm text-apple-text-2">
        Lo más visto en YouTube, ordenado por visualizaciones.
      </p>
    </div>

    <div class="flex flex-wrap items-center gap-3">
      <label class="flex items-center gap-2 text-sm text-apple-text-2">
        <span class="sr-only">Región</span>
        <select
          value={region}
          onchange={(e) => onRegionChange((e.currentTarget as HTMLSelectElement).value as Region)}
          class="rounded-apple border border-apple-border bg-apple-surface px-3 py-1.5 text-sm text-apple-text shadow-apple-sm transition-colors hover:border-apple-text-2 focus:border-apple-accent focus:outline-none"
        >
          {#each REGIONS as r (r.code)}
            <option value={r.code}>{r.label}</option>
          {/each}
        </select>
      </label>

      <label class="flex items-center gap-2 text-sm text-apple-text-2">
        <span class="sr-only">Idioma</span>
        <select
          value={language}
          onchange={(e) => onLanguageChange((e.currentTarget as HTMLSelectElement).value as Language)}
          class="rounded-apple border border-apple-border bg-apple-surface px-3 py-1.5 text-sm text-apple-text shadow-apple-sm transition-colors hover:border-apple-text-2 focus:border-apple-accent focus:outline-none"
        >
          {#each LANGUAGES as l (l.code)}
            <option value={l.code}>{l.label}</option>
          {/each}
        </select>
      </label>

      <button
        type="button"
        onclick={onRefresh}
        disabled={refreshing}
        aria-label="Refrescar"
        class="inline-flex items-center gap-1.5 rounded-apple border border-apple-border bg-apple-surface px-3 py-1.5 text-sm font-medium text-apple-text shadow-apple-sm transition-all duration-250 ease-apple hover:border-apple-text-2 disabled:cursor-not-allowed disabled:opacity-60"
      >
        <RefreshCw size={14} class={refreshing ? 'animate-spin' : ''} aria-hidden="true" />
        Refrescar
      </button>
    </div>
  </div>
</header>
