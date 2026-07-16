<script lang="ts">
  import Header from '$components/Header.svelte';
  import VideoGrid from '$components/VideoGrid.svelte';
  import Pagination from '$components/Pagination.svelte';
  import ErrorState from '$components/ErrorState.svelte';
  import Footer from '$components/Footer.svelte';
  import { videosStore } from '$stores/videos';
  import type { Language, Region } from '$lib/types';

  // Kick off the initial load on mount.
  $effect(() => {
    videosStore.load();
  });

  const handleRegionChange = (next: Region) => {
    void videosStore.setRegionLanguage(next, videosStore.state.language);
  };

  const handleLanguageChange = (next: Language) => {
    void videosStore.setRegionLanguage(videosStore.state.region, next);
  };

  const handleRefresh = () => {
    void videosStore.refresh();
  };

  const handleRetry = () => {
    void videosStore.load();
  };

  const handlePageChange = (next: number) => {
    void videosStore.goToPage(next);
  };
</script>

<div class="flex min-h-screen flex-col bg-apple-bg text-apple-text">
  <Header
    region={videosStore.state.region}
    language={videosStore.state.language}
    onRegionChange={handleRegionChange}
    onLanguageChange={handleLanguageChange}
    onRefresh={handleRefresh}
    refreshing={videosStore.state.status === 'loading' && videosStore.state.data !== null}
  />

  <main class="flex-1">
    {#if videosStore.state.status === 'error'}
      <ErrorState
        code={videosStore.state.error?.code}
        message={videosStore.state.error?.message}
        onRetry={handleRetry}
      />
    {:else}
      <VideoGrid
        videos={videosStore.items}
        loading={videosStore.state.status === 'loading' || videosStore.state.status === 'idle'}
        page={videosStore.state.page}
        pageSize={videosStore.state.pageSize}
      />

      {#if videosStore.state.status === 'success'}
        <Pagination
          page={videosStore.state.page}
          totalPages={videosStore.totalPages}
          onChange={handlePageChange}
        />
      {/if}
    {/if}
  </main>

  <Footer
    fetchedAt={videosStore.metadata?.fetched_at ?? null}
    region={videosStore.state.region}
    language={videosStore.state.language}
  />
</div>
