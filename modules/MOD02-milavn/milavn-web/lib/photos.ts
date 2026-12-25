/* Photographs. A plan always has one (its own, or the service's pick from the title). A circle whose organiser has
 * not added a cover yet gets a photograph of what it does, from the same set. */

const TOPICS: [string, RegExp][] = [
  ['kw-biryani', /biryani/], ['kw-badminton', /badminton|shuttle/], ['kw-cricket', /cricket/], ['kw-football', /football|soccer|futsal/], ['kw-tennis', /tennis|pickleball|padel/], ['kw-golf', /golf/],
  ['kw-swim', /swim/], ['kw-riding', /horse|equestrian|polo/], ['kw-cycling', /\brid(e|er|ers|ing)\b|cycl|bike/], ['kw-yoga', /yoga|meditat|pranayam|wellness/], ['kw-running', /\brun\b|running|runner|marathon/],
  ['kw-trek', /trek|hik|trail/], ['kw-gym', /gym|fitness|workout/], ['kw-chess', /chess/], ['kw-boardgames', /board ?game|games|ludo|carrom/], ['kw-cooking', /cook|baking/],
  ['kw-dinner', /dinner|lunch|supper|food/], ['kw-bookclub', /book|read|chapter/], ['kw-photowalk', /photo|camera/], ['kw-art', /\bart\b|paint|pottery/], ['kw-dance', /danc|garba|dandiya/],
  ['kw-guitar', /guitar|sing|bhajan|jam\b/], ['kw-music', /music|concert/], ['kw-coffee', /coffee|chai|caf[eé]/], ['kw-temple', /temple|satsang|devotion|spiritual|puja|yatra/], ['kw-cleanup', /clean-?up|plantation|swachh|tree|nature/],
  ['kw-founders', /startup|business|founder|network|career/], ['kw-boating', /boat|sail|travel|trip/], ['kw-family', /famil|parent|samaj/], ['help', /volunteer|seva|help|donat/], ['learn', /learn|study|class/], ['play', /sport/],
];
export function circlePhoto(c: { name: string; cover_url?: string | null; topic?: string | null; kind_label?: string | null }): string {
  if (c.cover_url) return c.cover_url;
  const hit = (words: string) => TOPICS.find(([, re]) => re.test(words.toLowerCase()))?.[0];
  return `/assets/covers/${hit(c.name) ?? hit(`${c.topic ?? ''} ${c.kind_label ?? ''}`) ?? 'meet'}.jpg`;
}

/* Where the subject of each stock photograph is, so that no crop, wide or tall, cuts off a face. */
const FOCUS: Record<string, string> = {
  'kw-badminton': '67% 45%', play: '67% 45%', 'kw-biryani': '50% 65%', 'kw-cooking': '62% 40%', 'kw-cricket': '82% 60%', 'kw-cycling': '40% 40%', 'kw-dance': '50% 14%', 'kw-dinner': '48% 45%',
  'kw-football': '50% 85%', 'kw-founders': '56% 40%', 'kw-golf': '66% 45%', 'kw-gym': '47% 20%', 'kw-photowalk': '62% 25%', 'kw-riding': '74% 45%', 'kw-running': '58% 50%', 'kw-talk': '65% 60%',
  'kw-temple': '70% 50%', 'kw-tennis': '46% 45%', 'kw-trek': '70% 45%', 'kw-yoga': '70% 60%', celebrate: '55% 40%', explore: '55% 55%', meet: '76% 40%', professional: '66% 50%', work: '60% 45%',
};
export function focusOf(src: string | null | undefined): string | undefined {
  const name = src?.match(/^\/assets\/covers\/(.+?)\.jpg$/)?.[1];
  return name ? FOCUS[name] : '50% 35%'; // a member's own photo: people are usually above the middle
}
