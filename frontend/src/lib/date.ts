export const todayIso = (): string => new Date().toISOString().slice(0, 10);
export const isoNDaysAgo = (days: number): string => { const date = new Date(); date.setUTCDate(date.getUTCDate() - days); return date.toISOString().slice(0, 10); };
export const dateInputToIso = (value: string): string => `${value}T00:00:00.000Z`;
