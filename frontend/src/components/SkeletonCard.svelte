<script lang="ts">
  // Placeholder card shown while a page is loading.
  // Visually matches VideoCard to prevent layout shift.
</script>

<div
  class="overflow-hidden rounded-apple-lg bg-apple-surface shadow-apple-sm ring-1 ring-apple-border"
  aria-hidden="true"
>
  <div class="skeleton-shimmer aspect-video w-full"></div>
  <div class="flex flex-col gap-3 p-4">
    <div class="skeleton-shimmer h-4 w-11/12 rounded"></div>
    <div class="skeleton-shimmer h-4 w-7/12 rounded"></div>
    <div class="skeleton-shimmer mt-1 h-3 w-5/12 rounded"></div>
  </div>
</div>
