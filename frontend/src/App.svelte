<script lang="ts">
  import { onMount } from 'svelte';
  import Header, { type AppView } from '$components/Header.svelte';
  import FilterDrawer from '$components/FilterDrawer.svelte';
  import ActiveFilters from '$components/ActiveFilters.svelte';
  import VideoGrid from '$components/VideoGrid.svelte';
  import ChannelChips from '$components/ChannelChips.svelte';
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

  const page = (n: number) => void videosStore.goToPage(n);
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

  {#if view === 'videos' && videosStore.state.mode === 'trending' && videosStore.availableChannels.length > 0}
    <ChannelChips
      channels={videosStore.availableChannels}
      activeId={videosStore.state.channelFilter}
      onSelect={(c: ChannelId | null) => {
        videosStore.setChannelFilter(c);
        void videosStore.applyFilters();
      }}
    />
  {/if}

  <FilterDrawer
    open={filtersOpen}
    region={videosStore.state.region}
    language={videosStore.state.language}
    sortBy={videosStore.state.sortBy}
    channelFilter={videosStore.state.channelFilter}
    channelId={videosStore.state.channelId}
    videoDuration={videosStore.state.videoDuration}
    topicId={videosStore.state.topicId}
    availableChannels={videosStore.availableChannels}
    datePreset={videosStore.state.dateFilter.preset}
    customAfter={videosStore.state.dateFilter.after}
    customBefore={videosStore.state.dateFilter.before}
    mode={videosStore.state.mode}
    {view}
    onClose={() => (filtersOpen = false)}
    onRegionChange={(r) => void videosStore.setRegionLanguage(r, videosStore.state.language)}
    onLanguageChange={(l) => void videosStore.setRegionLanguage(videosStore.state.region, l)}
    onSortChange={(s: SortBy) => void videosStore.setSortBy(s)}
    onChannelChange={(c: ChannelId | null) => void videosStore.setChannelFilter(c)}
    onChannelIdChange={(c: ChannelId | null) => void videosStore.setChannelId(c)}
    onVideoDurationChange={(d: VideoDuration) => void videosStore.setVideoDuration(d)}
    onTopicChange={(t) => void videosStore.setTopicId(t)}
    onDateChange={(d: DatePreset, a?: string, b?: string) =>
      void videosStore.setDatePreset(d, a, b)}
    onReset={() => void videosStore.resetFilters()}
  />

  <main class="flex-1">
    {#if view === 'niches'}
      <NicheComparator region={videosStore.state.region} language={videosStore.state.language} />
    {:else if videosStore.state.status === 'error'}
      <ErrorState
        code={videosStore.state.error?.code}
        message={videosStore.state.error?.message}
        onRetry={() => void videosStore.load()}
      />
    {:else}
      {#if videosStore.state.status === 'success' && videosStore.totalPages > 1}
        <Pagination page={videosStore.state.page} totalPages={videosStore.totalPages} onChange={page} />
      {/if}
      {#if view === 'channels'}
        <ChannelGrid
          channels={videosStore.channels}
          loading={videosStore.state.status === 'loading'}
          needsQuery={videosStore.channelsNeedQuery}
        />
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
  </main>
  <Footer
    fetchedAt={videosStore.metadata?.fetched_at ?? null}
    region={videosStore.state.region}
    language={videosStore.state.language}
  />
</div>
