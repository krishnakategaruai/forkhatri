/* "Show up" (thesis §67): one tap puts the activity into the phone's own
 * calendar. A minimal RFC 5545 VEVENT, opened as a data URL so it works with
 * no server round-trip; the in-app Calendar (FR024) stays the community view. */

const CRLF = String.fromCharCode(13, 10);

function stamp(d: Date): string {
  return d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z');
}

function escapeText(s: string): string {
  return s.replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n');
}

export function buildIcs(opts: { uid: string; title: string; start: string; durationMinutes?: number; times?: [string, string | null][]; location?: string; description?: string; url?: string }): string {
  // A course puts each class day in the calendar, not one block from the first day to the last.
  const slots: [string, string | null][] = opts.times?.length ? opts.times : [[opts.start, null]];
  const events = slots.flatMap(([from, to], i) => {
    const start = new Date(from);
    const end = to ? new Date(to) : new Date(start.getTime() + (opts.durationMinutes ?? 120) * 60 * 1000);
    return [
      'BEGIN:VEVENT',
      `UID:${opts.uid}${slots.length > 1 ? `-${i + 1}` : ''}@milavn.forkhatri`,
      `DTSTAMP:${stamp(new Date())}`,
      `DTSTART:${stamp(start)}`,
      `DTEND:${stamp(end)}`,
      `SUMMARY:${escapeText(opts.title)}`,
      opts.location ? `LOCATION:${escapeText(opts.location)}` : '',
      opts.description ? `DESCRIPTION:${escapeText(opts.description)}` : '',
      opts.url ? `URL:${opts.url}` : '',
      'END:VEVENT',
    ];
  });
  const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//ForKhatri//Milavn//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', ...events, 'END:VCALENDAR'].filter(Boolean);
  return lines.join(CRLF) + CRLF;
}

export function icsDataUrl(ics: string): string {
  return `data:text/calendar;charset=utf-8,${encodeURIComponent(ics)}`;
}
