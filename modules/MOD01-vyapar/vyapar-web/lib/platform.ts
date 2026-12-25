/** The ForKhatri sign-in page, set to bring the person straight back here; null when this host has none. */
export function signInHref(): string | null {
  const home = process.env.NEXT_PUBLIC_PLATFORM_URL;
  if (!home) return null;
  const root = home.replace(/\/+$/, "");
  return typeof window === "undefined" ? `${root}/` : `${root}/?return_to=${encodeURIComponent(window.location.href)}`;
}
