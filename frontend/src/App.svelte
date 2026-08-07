<script lang="ts">
  import { onMount } from 'svelte';
  import Header, { type AppView } from '$components/Header.svelte';
  import FilterDrawer from '$components/FilterDrawer.svelte';
  import ActiveFilters from '$components/ActiveFilters.svelte';
  import VideoGrid from '$components/VideoGrid.svelte';
  import { Tv } from '@lucide/svelte';
  import ChannelGrid from '$components/ChannelGrid.svelte';
  import NicheComparator from '$components/NicheComparator.svelte';
  import Pagination from '$components/Pagination.svelte';
  import ErrorState from '$components/ErrorState.svelte';
  import Footer from '$components/Footer.svelte';
  import { videosStore } from '$stores/videos';
  import type { ChannelId, DatePreset, SortBy, VideoDuration } from '$lib/types';

  let view = $state<AppView>('videos');
  let filtersOpen = $state(false);

  onMount(() => {
    void videosStore.load();
  });

  // When the Filters panel opens, seed the draft from the applied state — but
  // only if the user hasn't left pending changes staged. `draftDirty` survives
  // close-without-apply so "Conservar pendientes" keeps working across opens.
  $effect(() => {
    if (filtersOpen && !videosStore.state.draftDirty) {
      videosStore.syncDraftFromState();
    }
  });

  const page = (n: number) => {
    void videosStore.goToPage(n);
    // After navigating pages, bring the user back to the top so they don't
    // lose context. Defer until after the DOM updates so the new page's
    // first row is in view, not the old page's last row.
    requestAnimationFrame(() => window.scrollTo({ top: 0, behavior: 'smooth' }));
  };
  const changeView = (next: AppView) => {
    view = next;
    if (next === 'channels') void videosStore.setMode('channels');
    else if (next === 'videos') void videosStore.setMode('search');
  };
</script>

<div class="flex min-h-screen flex-col bg-apple-bg text-apple-text">
  <Header
    region={videosStore.state.region}
    language={videosStore.state.language}
    sortBy={videosStore.state.sortBy}
    channelFilter={videosStore.state.channelFilter}
    channelId={videosStore.state.channelId}
    videoDuration={videosStore.state.videoDuration}
    topicId={videosStore.state.topicId}
    availableChannels={videosStore.availableChannels}
    query={videosStore.state.query}
    mode={videosStore.state.mode}
    {view}
    datePreset={videosStore.state.dateFilter.preset}
    customAfter={videosStore.state.dateFilter.after}
    customBefore={videosStore.state.dateFilter.before}
    {filtersOpen}
    onFiltersOpenChange={(next) => (filtersOpen = next)}
    onViewChange={changeView}
    onRegionChange={(r) => void videosStore.setRegionLanguage(r, videosStore.state.language)}
    onLanguageChange={(l) => void videosStore.setRegionLanguage(videosStore.state.region, l)}
    onSortChange={(s: SortBy) => void videosStore.setSortBy(s)}
    onChannelChange={(c: ChannelId | null) => void videosStore.setChannelFilter(c)}
    onChannelIdChange={(c: ChannelId | null) => void videosStore.setChannelId(c)}
    onVideoDurationChange={(d: VideoDuration) => void videosStore.setVideoDuration(d)}
    onTopicChange={(t) => void videosStore.setTopicId(t)}
    onQueryChange={(q) => videosStore.setQuery(q)}
    onQuerySubmit={() => void videosStore.submitQuery()}
    onQueryClear={() => void videosStore.clearQuery()}
    onDateChange={(d: DatePreset, a?: string, b?: string) =>
      void videosStore.setDatePreset(d, a, b)}
    onRefresh={() => void videosStore.refresh()}
    refreshing={videosStore.state.status === 'loading' && videosStore.state.data !== null}
  />

  {#if view !== 'niches'}
    <ActiveFilters {view} availableChannels={videosStore.availableChannels} onOpenDrawer={() => (filtersOpen = true)} />
  {/if}

  <FilterDrawer
    open={filtersOpen}
    draftRegion={videosStore.state.draft.region}
    draftLanguage={videosStore.state.draft.language}
    draftSortBy={videosStore.state.draft.sortBy}
    draftChannelFilter={videosStore.state.draft.channelFilter}
    draftChannelId={videosStore.state.draft.channelId}
    draftVideoDuration={videosStore.state.draft.videoDuration}
    draftTopicId={videosStore.state.draft.topicId}
    availableChannels={videosStore.availableChannels}
    draftDatePreset={videosStore.state.draft.dateFilter.preset}
    draftCustomAfter={videosStore.state.draft.dateFilter.after}
    draftCustomBefore={videosStore.state.draft.dateFilter.before}
    mode={videosStore.state.mode}
    {view}
    onClose={() => (filtersOpen = false)}
    onDraftRegionChange={(r) => videosStore.setDraftRegionLanguage(r, videosStore.state.draft.language)}
    onDraftLanguageChange={(l) => videosStore.setDraftRegionLanguage(videosStore.state.draft.region, l)}
    onDraftSortChange={(s: SortBy) => videosStore.setDraftSortBy(s)}
    onDraftChannelChange={(c: ChannelId | null) => videosStore.setDraftChannelFilter(c)}
    onDraftChannelIdChange={(c: ChannelId | null) => videosStore.setDraftChannelId(c)}
    onDraftVideoDurationChange={(d: VideoDuration) => videosStore.setDraftVideoDuration(d)}
    onDraftTopicChange={(t) => videosStore.setDraftTopicId(t)}
    onDraftDateChange={(d: DatePreset, a?: string, b?: string) =>
      videosStore.setDraftDatePreset(d, a, b)}
    onApply={() => void videosStore.applyDraft()}
    onResetDraft={() => videosStore.resetDraft()}
  />

  <main class="flex-1">
    {#if view === 'niches'}
      <NicheComparator region={videosStore.state.region} language={videosStore.state.language} />
    {:else}
      <ActiveFilters
        {view}
        mode={videosStore.state.mode}
        region={videosStore.state.region}
        language={videosStore.state.language}
        sortBy={videosStore.state.sortBy}
        videoDuration={videosStore.state.videoDuration}
        datePreset={videosStore.state.dateFilter.preset}
        channelId={videosStore.state.channelId}
        channelFilter={videosStore.state.channelFilter}
        topicId={videosStore.state.topicId}
        availableChannels={videosStore.availableChannels}
        onRegionChange={(r) => void videosStore.setRegionLanguage(r, videosStore.state.language)}
        onLanguageChange={(l) => void videosStore.setRegionLanguage(videosStore.state.region, l)}
        onSortChange={(s: SortBy) => void videosStore.setSortBy(s)}
        onVideoDurationChange={(d: VideoDuration) => void videosStore.setVideoDuration(d)}
        onDateChange={(d: DatePreset, a?: string, b?: string) =>
          void videosStore.setDatePreset(d, a, b)}
        onChannelIdChange={(c: ChannelId | null) => void videosStore.setChannelId(c)}
        onChannelChange={(c: ChannelId | null) => void videosStore.setChannelFilter(c)}
        onTopicChange={(t) => void videosStore.setTopicId(t)}
        onReset={() => void videosStore.resetFilters()}
      />
      {#if view === 'videos' && videosStore.state.mode === 'trending' && videosStore.availableChannels.length > 0}
        <div class="mx-auto max-w-7xl px-4 pt-3 sm:px-8">
          {#if videosStore.state.showChannelChips}
            <ChannelChips
              channels={videosStore.availableChannels}
              activeId={videosStore.state.channelFilter}
              onSelect={(c) => void videosStore.setChannelFilter(c)}
            />
            <div class="mt-2">
              <button
                type="button"
                onclick={() => videosStore.toggleChannelChips()}
                class="inline-flex items-center gap-1.5 rounded-full border border-apple-border bg-apple-surface px-3 py-1 text-xs font-medium text-apple-text-2 shadow-apple-sm transition hover:border-apple-text-2 hover:text-apple-text focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
                aria-expanded="true"
              >
                Ocultar canales
              </button>
            </div>
          {:else}
            <button
              type="button"
              onclick={() => videosStore.toggleChannelChips()}
              class="inline-flex items-center gap-1.5 rounded-full border border-apple-border bg-apple-surface px-3 py-1.5 text-sm font-medium text-apple-text shadow-apple-sm transition hover:border-apple-text-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-apple-accent"
              aria-expanded="false"
            >
              <Tv size={14} aria-hidden="true" />
              Filtrar por canal ({videosStore.availableChannels.length} disponibles)
            </button>
          {/if}
        </div>
      {/if}
      {#if view === 'channels'}
        <ChannelGrid
          channels={videosStore.channels}
          loading={videosStore.state.status === 'loading'}
          needsQuery={videosStore.channelsNeedQuery}
        />
      {:else}
        {#if videosStore.state.status === 'success' && videosStore.totalPages > 1}
          <Pagination page={videosStore.state.page} totalPages={videosStore.totalPages} onChange={page} />
        {/if}
        {#if view === 'channels'}
          {#if !videosStore.state.channelsInitialized && !videosStore.state.query && !videosStore.state.topicId}
            <section
              class="mx-auto max-w-2xl px-4 py-12 text-center sm:px-8"
              aria-label="Descubrir canales"
            >
              <div
                class="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-full bg-apple-accent/10 text-apple-accent"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  width="26"
                  height="26"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  aria-hidden="true"
                >
                  <path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
              </div>
              <h2 class="text-xl font-semibold text-apple-text">Descubre canales</h2>
              <p class="mx-auto mt-2 max-w-md text-sm text-apple-text-2">
                Explora los canales más populares para esta región e idioma, o escribe en
                el buscador para encontrar canales por tema.
              </p>
              <button
                type="button"
                onclick={() => void videosStore.discoverPopularChannels()}
                class="mt-6 inline-flex min-h-11 items-center gap-2 rounded-apple bg-apple-accent px-5 text-sm font-semibold text-white shadow-apple-sm transition-all duration-250 ease-apple hover:bg-apple-accent/90 focus-visible:ring-2 focus-visible:ring-apple-accent focus-visible:ring-offset-2"
              >
                Ver canales
              </button>
            </section>
          {:else}
            <ChannelGrid
              channels={videosStore.channels}
              loading={videosStore.state.status === 'loading' || videosStore.state.status === 'idle'}
            />
          {/if}
        {:else}
          <VideoGrid
            videos={videosStore.items}
            loading={videosStore.state.status === 'loading' || videosStore.state.status === 'idle'}
            page={videosStore.state.page}
            pageSize={videosStore.state.pageSize}
          />
        {/if}
        {#if videosStore.state.status === 'success' && videosStore.totalPages > 1}
          <Pagination page={videosStore.state.page} totalPages={videosStore.totalPages} onChange={page} />
        {/if}
      {/if}
    {/if}
  </main>
  <Footer
    fetchedAt={videosStore.metadata?.fetched_at ?? null}
    region={videosStore.state.region}
    language={videosStore.state.language}
  />
</div>
