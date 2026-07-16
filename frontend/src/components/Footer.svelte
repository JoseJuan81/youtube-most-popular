<script lang="ts">
  import { formatAbsoluteDate, formatPublishedAt } from '$lib/format';

  interface Props {
    fetchedAt: string | null;
    region: string;
    language: string;
  }

  const { fetchedAt, region, language }: Props = $props();
</script>

<footer class="border-t border-apple-border bg-apple-bg">
  <div
    class="mx-auto flex max-w-7xl flex-col gap-2 px-6 py-6 text-sm text-apple-text-2 sm:flex-row sm:items-center sm:justify-between sm:px-8"
  >
    <p>
      Datos de
      <a
        href="https://developers.google.com/youtube/v3"
        target="_blank"
        rel="noopener noreferrer"
        class="text-apple-text underline-offset-2 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
      >
        YouTube Data API v3
      </a>
      · Región {region} · Idioma {language}
    </p>
    {#if fetchedAt}
      <p>
        Última actualización:
        <time datetime={fetchedAt} title={formatAbsoluteDate(fetchedAt)}>
          {formatPublishedAt(fetchedAt)}
        </time>
      </p>
    {/if}
  </div>
</footer>
