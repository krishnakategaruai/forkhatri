// [Owner round 2026-12-20] "Look around first": a member who has not done
// the 3-question start may browse Discover for this browser session. The
// choice lives in sessionStorage, so the start is offered again on the next
// visit. It never records consent: actions that write (post, apply, quote)
// still ask for the terms at that moment, as they already do.
const KEY = "vy-browse";

export function startBrowsing(): void {
  try {
    sessionStorage.setItem(KEY, "1");
  } catch {
    /* private mode: Discover will offer the start again, as before */
  }
}

export function isBrowsing(): boolean {
  try {
    return sessionStorage.getItem(KEY) === "1";
  } catch {
    return false;
  }
}
