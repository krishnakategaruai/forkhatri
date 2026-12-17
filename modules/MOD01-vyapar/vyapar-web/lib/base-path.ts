/* Where this app is mounted on its host: "" at the root of :3011 in development,
 * "/vyapar" when every ForKhatri app shares one address (NEXT_PUBLIC_BASE_PATH).
 *
 * next/link and router.push add the prefix themselves. Plain <a href>, share
 * links and window.location do not, and go through withBasePath(). */
export const BASE_PATH = (process.env.NEXT_PUBLIC_BASE_PATH ?? "").replace(/\/+$/, "");

/** "/listings/1" -> "/vyapar/listings/1" when mounted under a prefix; other links are untouched. */
export function withBasePath(href: string): string {
  return BASE_PATH && href.startsWith("/") && !href.startsWith("//") ? `${BASE_PATH}${href}` : href;
}
