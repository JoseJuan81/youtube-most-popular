import { describe, expect, it } from 'vitest';

import {
  formatAbsoluteDate,
  formatDuration,
  formatPublishedAt,
  formatViews,
} from './format';

describe('formatViews', () => {
  it('returns dashes for invalid input', () => {
    expect(formatViews(Number.NaN)).toBe('—');
    expect(formatViews(-1)).toBe('—');
    expect(formatViews(Number.POSITIVE_INFINITY)).toBe('—');
  });

  it('formats sub-thousand counts with locale separator', () => {
    expect(formatViews(0)).toBe('0');
    expect(formatViews(942)).toBe('942');
  });

  it('formats thousands with k', () => {
    expect(formatViews(1_500)).toBe('1.5k');
    expect(formatViews(15_000)).toBe('15k');
  });

  it('formats millions with M', () => {
    expect(formatViews(1_500_000)).toBe('1.5M');
    expect(formatViews(250_000_000)).toBe('250M');
  });

  it('formats billions with B', () => {
    expect(formatViews(1_500_000_000)).toBe('1.5B');
  });

  it('strips trailing .0', () => {
    expect(formatViews(2_000)).toBe('2k');
    expect(formatViews(5_000_000)).toBe('5M');
  });
});

describe('formatPublishedAt', () => {
  const NOW = Date.parse('2026-07-16T12:00:00Z');

  it('returns empty string for invalid input', () => {
    expect(formatPublishedAt('not a date', NOW)).toBe('');
  });

  it('returns "ahora" for future timestamps', () => {
    const future = new Date(NOW + 60_000).toISOString();
    expect(formatPublishedAt(future, NOW)).toBe('ahora');
  });

  it('returns "hace un momento" for under a minute', () => {
    const past = new Date(NOW - 30_000).toISOString();
    expect(formatPublishedAt(past, NOW)).toBe('hace un momento');
  });

  it('uses minutes for under an hour', () => {
    const past = new Date(NOW - 5 * 60_000).toISOString();
    expect(formatPublishedAt(past, NOW)).toBe('hace 5 min');
  });

  it('uses hours for under a day', () => {
    const past = new Date(NOW - 3 * 60 * 60_000).toISOString();
    expect(formatPublishedAt(past, NOW)).toBe('hace 3 h');
  });

  it('uses days for under a week', () => {
    const past = new Date(NOW - 2 * 24 * 60 * 60_000).toISOString();
    expect(formatPublishedAt(past, NOW)).toBe('hace 2 d');
  });

  it('uses weeks for under a month', () => {
    const past = new Date(NOW - 14 * 24 * 60 * 60_000).toISOString();
    expect(formatPublishedAt(past, NOW)).toBe('hace 2 sem');
  });

  it('uses months for under a year', () => {
    const past = new Date(NOW - 60 * 24 * 60 * 60_000).toISOString();
    expect(formatPublishedAt(past, NOW)).toBe('hace 2 meses');
  });

  it('uses years for more than a year', () => {
    const past = new Date(NOW - 2 * 365 * 24 * 60 * 60_000).toISOString();
    expect(formatPublishedAt(past, NOW)).toBe('hace 2 años');
  });
});

describe('formatAbsoluteDate', () => {
  it('returns empty string for invalid input', () => {
    expect(formatAbsoluteDate('not a date')).toBe('');
  });

  it('formats a real date in Spanish', () => {
    expect(formatAbsoluteDate('2024-01-15T10:00:00Z')).toContain('2024');
    expect(formatAbsoluteDate('2024-01-15T10:00:00Z')).toContain('ene');
  });
});

describe('formatDuration', () => {
  it('returns empty string for invalid input', () => {
    expect(formatDuration(Number.NaN)).toBe('');
    expect(formatDuration(-1)).toBe('');
  });

  it('formats zero', () => {
    expect(formatDuration(0)).toBe('0:00');
  });

  it('formats seconds-only durations', () => {
    expect(formatDuration(45)).toBe('0:45');
  });

  it('formats minute-second durations without leading hour', () => {
    expect(formatDuration(83)).toBe('1:23');
    expect(formatDuration(599)).toBe('9:59');
  });

  it('formats hour-minute-second durations', () => {
    expect(formatDuration(3661)).toBe('1:01:01');
    expect(formatDuration(45_000)).toBe('12:30:00');
  });
});
