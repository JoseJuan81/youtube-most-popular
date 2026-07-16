<script lang="ts">
  // Empty state shown when the API returns zero videos for the current filter.
</script>

<section class="flex flex-col items-center gap-4 py-16 text-center" aria-live="polite">
  <div
    class="flex h-16 w-16 items-center justify-center rounded-full bg-apple-border/50 text-apple-text-2"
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
      <polygon points="23 7 16 12 23 17 23 7"></polygon>
      <rect x="1" y="5" width="15" height="14" rx="2" ry="2"></rect>
    </svg>
  </div>
  <h2 class="text-2xl font-semibold tracking-tight text-apple-text">Sin resultados</h2>
  <p class="max-w-md text-base text-apple-text-2">
    YouTube no devolvió videos en tendencia para esta región e idioma.
  </p>
</section>
