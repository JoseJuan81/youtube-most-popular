/** Typed access to Vite-injected environment variables.
 *
 * Vite exposes env vars prefixed with `VITE_` at build time via
 * `import.meta.env`. We capture them in one place so the rest of the
 * code can import typed constants instead of touching `import.meta.env`.
 *
 * Defaults match the PRD: API served by Vite's dev proxy at `/api`,
 * region ES, language es.
 */

export interface AppEnv {
  /** Base URL for the backend API. Empty string means "use Vite's `/api` proxy". */
  apiBaseUrl: string;
  /** Default region code (ISO 3166-1 alpha-2, upper-case). */
  defaultRegion: string;
  /** Default language code (ISO 639-1, lower-case). */
  defaultLanguage: string;
}

const env = import.meta.env as unknown as {
  VITE_API_BASE_URL?: string;
  VITE_DEFAULT_REGION?: string;
  VITE_DEFAULT_LANGUAGE?: string;
};

export const appEnv: AppEnv = {
  apiBaseUrl: env.VITE_API_BASE_URL ?? '',
  defaultRegion: env.VITE_DEFAULT_REGION ?? 'ES',
  defaultLanguage: env.VITE_DEFAULT_LANGUAGE ?? 'es',
};
