/** Pure formatting helpers used across the UI.
 *
 * - `formatViews(n)`: "1.2M", "15K", "942" — compact human-readable.
 * - `formatPublishedAt(iso, now)`: "hace 3 horas", "ayer", "hace 2 semanas".
 * - `formatAbsoluteDate(iso)`: "15 ene 2024".
 * - `formatDuration(seconds)`: "1:23:45", "12:34".
 *
 * All functions are total (any input returns a sensible value) and locale-aware
 * via `Intl.DateTimeFormat` / `Intl.NumberFormat`.
 */

const NUMBER_FORMAT = new Intl.NumberFormat('es-ES');

/** Compact view-count renderer: 1500000 → "1.5M". */
export function formatViews(count: number): string {
  if (!Number.isFinite(count) || count < 0) return '—';
  if (count < 1_000) return NUMBER_FORMAT.format(Math.round(count));
  if (count < 1_000_000) {
    return trim(`${count / 1_000}k`);
  }
  if (count < 1_000_000_000) {
    return trim(`${count / 1_000_000}M`);
  }
  return trim(`${count / 1_000_000_000}B`);
}

/** Strip trailing ".0" so "1500" doesn't render as "1.5k". */
function trim(value: string): string {
  return value.endsWith('.0') ? value.slice(0, -2) : value;
}

// ── Relative time ──────────────────────────────────────────────────────────

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
const WEEK = 7 * DAY;
const MONTH = 30 * DAY;
const YEAR = 365 * DAY;

/**
 * Return a Spanish relative-time string: "hace 5 min", "hace 3 horas", etc.
 *
 * `nowMs` defaults to `Date.now()`; tests can pass a frozen value.
 */
export function formatPublishedAt(iso: string, nowMs: number = Date.now()): string {
  const ts = Date.parse(iso);
  if (Number.isNaN(ts)) return '';
  const diff = nowMs - ts;
  if (diff < 0) return 'ahora';
  if (diff < MINUTE) return 'hace un momento';
  if (diff < HOUR) return `hace ${Math.floor(diff / MINUTE)} min`;
  if (diff < DAY) return `hace ${Math.floor(diff / HOUR)} h`;
  if (diff < WEEK) return `hace ${Math.floor(diff / DAY)} d`;
  if (diff < MONTH) return `hace ${Math.floor(diff / WEEK)} sem`;
  if (diff < YEAR) return `hace ${Math.floor(diff / MONTH)} meses`;
  return `hace ${Math.floor(diff / YEAR)} años`;
}

// ── Absolute date ──────────────────────────────────────────────────────────

const DATE_FORMAT = new Intl.DateTimeFormat('es-ES', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
});

/** "15 ene 2024" — for tooltips on the relative-time label. */
export function formatAbsoluteDate(iso: string): string {
  const ts = Date.parse(iso);
  if (Number.isNaN(ts)) return '';
  return DATE_FORMAT.format(new Date(ts));
}

// ── Duration ───────────────────────────────────────────────────────────────

/** Seconds → "h:mm:ss" or "m:ss". */
export function formatDuration(totalSeconds: number): string {
  if (!Number.isFinite(totalSeconds) || totalSeconds < 0) return '';
  const s = Math.floor(totalSeconds);
  const hours = Math.floor(s / 3600);
  const minutes = Math.floor((s % 3600) / 60);
  const seconds = s % 60;
  const mm = String(minutes).padStart(hours > 0 ? 2 : 1, '0');
  const ss = String(seconds).padStart(2, '0');
  return hours > 0 ? `${hours}:${mm}:${ss}` : `${mm}:${ss}`;
}
