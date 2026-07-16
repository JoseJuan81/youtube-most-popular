<script lang="ts">
  import { ChevronLeft, ChevronRight } from '@lucide/svelte';

  interface Props {
    page: number;
    totalPages: number;
    onChange: (page: number) => void;
  }

  const { page, totalPages, onChange }: Props = $props();

  const hasPrev = $derived(page > 1);
  const hasNext = $derived(page < totalPages);
</script>

{#if totalPages > 1}
  <nav
    class="flex items-center justify-center gap-3 py-8"
    aria-label="Paginación"
  >
    <button
      type="button"
      onclick={() => hasPrev && onChange(page - 1)}
      disabled={!hasPrev}
      aria-label="Página anterior"
      class="inline-flex items-center gap-1 rounded-apple border border-apple-border bg-apple-surface px-3 py-2 text-sm font-medium text-apple-text shadow-apple-sm transition-all duration-250 ease-apple hover:border-apple-text-2 disabled:cursor-not-allowed disabled:opacity-50"
    >
      <ChevronLeft size={16} aria-hidden="true" />
      Anterior
    </button>

    <span class="text-sm tabular-nums text-apple-text-2">
      Página <strong class="font-semibold text-apple-text">{page}</strong> de {totalPages}
    </span>

    <button
      type="button"
      onclick={() => hasNext && onChange(page + 1)}
      disabled={!hasNext}
      aria-label="Página siguiente"
      class="inline-flex items-center gap-1 rounded-apple border border-apple-border bg-apple-surface px-3 py-2 text-sm font-medium text-apple-text shadow-apple-sm transition-all duration-250 ease-apple hover:border-apple-text-2 disabled:cursor-not-allowed disabled:opacity-50"
    >
      Siguiente
      <ChevronRight size={16} aria-hidden="true" />
    </button>
  </nav>
{/if}
