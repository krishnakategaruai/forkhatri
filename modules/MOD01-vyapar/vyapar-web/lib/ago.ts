/** "today", "yesterday", "3 days ago", "2 months ago" in the reader's language. */
export function agoText(iso: string, language: string, now: number = Date.now()): string {
  const day = (ms: number) => { const d = new Date(ms); return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86_400_000; };
  const days = Math.max(0, day(now) - day(Date.parse(iso)));
  const rtf = new Intl.RelativeTimeFormat(language, { numeric: "auto" });
  if (days < 30) return rtf.format(-days, "day");
  return days < 365 ? rtf.format(-Math.floor(days / 30), "month") : rtf.format(-Math.floor(days / 365), "year");
}
