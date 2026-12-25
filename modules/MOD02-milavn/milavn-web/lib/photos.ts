/* Photographs. A plan always has one (its own, or the service's pick from the title). A circle whose organiser has
 * not added a cover yet gets a photograph of what it does, from the same set. */

const TOPICS: [string, RegExp][] = [
  ['kw-badminton', /badminton|shuttle/], ['kw-cricket', /cricket/], ['kw-football', /football|soccer|futsal/], ['kw-tennis', /tennis|pickleball|padel/], ['kw-golf', /golf/],
  ['kw-swim', /swim/], ['kw-riding', /horse|equestrian|polo/], ['kw-cycling', /\brid(e|er|ers|ing)\b|cycl|bike/], ['kw-yoga', /yoga|meditat|pranayam|wellness/], ['kw-running', /\brun\b|running|runner|marathon/],
  ['kw-trek', /trek|hik|trail/], ['kw-gym', /gym|fitness|workout/], ['kw-chess', /chess/], ['kw-boardgames', /board ?game|games|ludo|carrom/], ['kw-biryani', /biryani/], ['kw-cooking', /cook|baking/],
  ['kw-dinner', /dinner|lunch|supper|food/], ['kw-bookclub', /book|read|chapter/], ['kw-photowalk', /photo|camera/], ['kw-art', /\bart\b|paint|pottery/], ['kw-dance', /danc|garba|dandiya/],
  ['kw-guitar', /guitar|sing|bhajan|jam\b/], ['kw-music', /music|concert/], ['kw-coffee', /coffee|chai|caf[eé]/], ['kw-temple', /temple|satsang|devotion|spiritual|puja|yatra/], ['kw-cleanup', /clean-?up|plantation|swachh|tree|nature/],
  ['kw-founders', /startup|business|founder|network|career/], ['kw-boating', /boat|sail|travel|trip/], ['kw-family', /famil|parent|samaj/], ['help', /volunteer|seva|help|donat/], ['learn', /learn|study|class/], ['play', /sport/],
];
export function circlePhoto(c: { name: string; cover_url?: string | null; topic?: string | null; kind_label?: string | null }): string {
  if (c.cover_url) return c.cover_url;
  const hit = (words: string) => TOPICS.find(([, re]) => re.test(words.toLowerCase()))?.[0];
  return `/assets/covers/${hit(c.name) ?? hit(`${c.topic ?? ''} ${c.kind_label ?? ''}`) ?? 'meet'}.jpg`;
}
