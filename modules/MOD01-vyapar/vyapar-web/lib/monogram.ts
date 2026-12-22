// [break-ui sweep 2026-12-22] The one letter in a name circle. charAt(0)
// splits Indian scripts mid-letter ("क्षमा" gave "क", "శ్రీనివాస్" gave "శ")
// and returns half of an emoji; a grapheme segment keeps the whole letter.
export function monogram(name: string | null | undefined): string {
  const s = (name ?? "").trim();
  if (!s) return "?";
  const first = new Intl.Segmenter(undefined, { granularity: "grapheme" }).segment(s)[Symbol.iterator]().next().value?.segment ?? s.charAt(0);
  return first.toUpperCase();
}
