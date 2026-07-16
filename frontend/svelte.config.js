import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

/** @type {import('@sveltejs/vite-plugin-svelte').SvelteConfig} */
export default {
  // Enable Svelte 5 features (runes are opt-in per component)
  preprocess: vitePreprocess(),
  compilerOptions: {
    // Runes are enabled per-file via `<svelte:options runes={true} />` or automatically
    // when using $state, $derived, $effect, $props. No global flag needed in Svelte 5.
  },
};
