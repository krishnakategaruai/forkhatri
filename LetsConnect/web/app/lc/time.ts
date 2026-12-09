// Shared working hours between two time zones. A working day is 9:00 to 18:00.
const START = 9;
const END = 18;

/** Minutes ahead of UTC right now, daylight saving included; null for an unknown zone. */
export function offsetMinutes(zone: string, at: Date): number | null {
  try {
    const parts = new Intl.DateTimeFormat("en-US", {
      timeZone: zone, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric",
    }).formatToParts(at);
    const n = (type: string) => Number(parts.find((p) => p.type === type)?.value);
    const asUtc = Date.UTC(n("year"), n("month") - 1, n("day"), n("hour"), n("minute"));
    return Math.round((asUtc - Math.floor(at.getTime() / 60000) * 60000) / 60000);
  } catch {
    return null;
  }
}

export interface Overlap {
  /** Hours both people are at work, 0 to 9. */
  hours: number;
  /** For each hour of MY day (0 to 23): am I, and are they, at work then? */
  cells: { mine: boolean; theirs: boolean }[];
}

export function overlap(mine: string, theirs: string, at: Date): Overlap | null {
  const a = offsetMinutes(mine, at);
  const b = offsetMinutes(theirs, at);
  if (a === null || b === null) return null;
  const shift = (b - a) / 60;
  const working = (h: number) => h >= START && h < END;
  const cells = Array.from({ length: 24 }, (_, h) => ({ mine: working(h), theirs: working((((h + shift) % 24) + 24) % 24) }));
  const gap = Math.abs(shift) % 24;
  const hours = Math.max(0, END - START - Math.min(gap, 24 - gap));
  return { hours, cells };
}

export function clockIn(zone: string, at: Date, locale: string): string {
  return new Intl.DateTimeFormat(locale, { timeZone: zone, hour: "numeric", minute: "2-digit" }).format(at);
}
