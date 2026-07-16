<script lang="ts">
  import type { ApiErrorCode } from '$lib/types';

  interface Props {
    code?: ApiErrorCode | string;
    message?: string;
    onRetry?: () => void;
  }

  const { code, message, onRetry }: Props = $props();

  const titles: Record<string, string> = {
    YOUTUBE_API_KEY_MISSING: 'Falta la API key de YouTube',
    YOUTUBE_QUOTA_EXCEEDED: 'Cuota diaria agotada',
    YOUTUBE_NETWORK_ERROR: 'No pudimos conectar con YouTube',
    YOUTUBE_PARSE_ERROR: 'YouTube devolvió una respuesta inesperada',
    INVALID_REGION: 'Región no válida',
    INVALID_LANGUAGE: 'Idioma no válido',
    INVALID_PAGE: 'Página no válida',
    INTERNAL_ERROR: 'Error inesperado',
  };

  const headline = $derived(code && titles[code] ? titles[code] : 'Algo salió mal');
</script>

<section
  class="flex flex-col items-center gap-4 py-16 text-center"
  role="alert"
  aria-live="polite"
>
  <div
    class="flex h-16 w-16 items-center justify-center rounded-full bg-apple-danger/10 text-apple-danger"
  >
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="32"
      height="32"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="10"></circle>
      <line x1="12" y1="8" x2="12" y2="12"></line>
      <line x1="12" y1="16" x2="12.01" y2="16"></line>
    </svg>
  </div>
  <h2 class="text-2xl font-semibold tracking-tight text-apple-text">{headline}</h2>
  {#if message}
    <p class="max-w-md text-base text-apple-text-2">{message}</p>
  {/if}
  {#if onRetry}
    <button
      type="button"
      onclick={onRetry}
      class="mt-2 inline-flex items-center justify-center rounded-apple bg-apple-accent px-6 py-2.5 text-sm font-medium text-white shadow-apple-sm transition-all duration-250 ease-apple hover:bg-apple-accent/90 focus-visible:ring-2 focus-visible:ring-apple-accent focus-visible:ring-offset-2"
    >
      Reintentar
    </button>
  {/if}
</section>
