/* What this member has already looked at in their circles, so a circle's ring on Home is lit only for something new.
 * Keys: a circle's id holds the time of its newest message seen; `plan:<id>` holds when that plan was seen.
 * Kept on this device; nobody else can see it, and nothing is sent to the server. */
export type Seen = Record<string, string>;
const key = (me: string) => `milavn.seen.${me}`;

export function readSeen(me: string): Seen {
  try { return JSON.parse(localStorage.getItem(key(me)) ?? '{}') as Seen; } catch { return {}; }
}
/** Remember these times; none ever moves backwards. */
export function markSeen(me: string, marks: Seen): Seen {
  const seen = readSeen(me);
  for (const [k, at] of Object.entries(marks)) if (!seen[k] || Date.parse(at) > Date.parse(seen[k])) seen[k] = at;
  try { localStorage.setItem(key(me), JSON.stringify(seen)); } catch { /* private window: the ring stays lit */ }
  return seen;
}
