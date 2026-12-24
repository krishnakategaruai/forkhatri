// One lit 3D object for a kind of work (public/art/<name>.webp, no background, so
// it stands on any tint), sized by its box. Decoration: the words beside it always
// say the same thing, so it is hidden from screen readers.
// Made by docs/start-film/things.py; a new name needs a picture from there.
import { BASE_PATH } from "@/lib/base-path";
import type { IconArt } from "@/app/components/discover/trades";

export type SceneName =
  | "auto" | "board" | "build" | "bulb" | "cake" | "camera" | "chai" | "clean" | "clinic" | "cool" | "gate" | "laptop" | "ledger" | "loud" | "mirror"
  | "paint" | "parcels" | "party" | "phone" | "plan" | "plant" | "pot" | "scales" | "scooter" | "sewing" | "shop" | "shut" | "tap" | "tools" | "wood"
  | "books" | "brush" | "car" | "chair" | "clapper" | "desk" | "dryer" | "fan" | "receipt" | "shower" | "sink" | "switch" | "tank" | "threads" | "tiffin" | "torch" | "truck";

const BY_CATEGORY: Record<string, SceneName> = {
  accounting_tax: "ledger", automotive: "auto", beauty_personal_care: "mirror", design_architecture: "plan", logistics: "scooter", education: "board",
  events: "party", food_catering: "pot", handicraft: "paint", health_wellness: "plant", healthcare: "clinic", home_repair: "tools",
  hospitality_housekeeping: "clean", legal: "scales", manufacturing_labour: "build", marketing: "loud", office_admin: "desk", media_photo: "camera",
  printing: "plan", sales_telecalling: "phone", software_it: "laptop", textiles_retail: "shop",
};
const BY_SKILL: Record<string, SceneName> = {
  plumbing: "tap", borewell_motor: "tank", electrical: "bulb", painter: "paint", carpenter: "wood", ac_technician: "cool", mason: "build", tile_fitter: "build",
  driver: "auto", packer: "parcels", cook: "pot", home_food: "pot", bakery: "cake", cakes: "cake", gardener: "plant", security_guard: "gate",
  tailoring: "sewing", counter_sales: "shop", kirana_store: "shop", shop_helper: "shop", wholesale: "parcels", video_editing: "clapper", graphic_designer: "plan",
};

/** The scene for a post or profile: its first skill that has one, else its category's, else by type. */
export function sceneFor(skills: readonly string[] | undefined, categoryOf: (slug: string) => string | null, type?: string): SceneName {
  for (const s of skills ?? []) {
    const hit = BY_SKILL[s] ?? BY_CATEGORY[s] ?? BY_CATEGORY[categoryOf(s) ?? ""];
    if (hit) return hit;
  }
  return type === "business" ? "shop" : type === "freelance" ? "laptop" : type === "training" ? "board" : type === "community" ? "party" : type === "local_service" ? "tools" : "ledger";
}

/** Work that fills a list has more than one picture, so posts beside each other differ. */
const MORE: Partial<Record<SceneName, SceneName[]>> = {
  tap: ["sink", "shower", "tank"], bulb: ["switch", "fan"], wood: ["chair"], paint: ["brush"], auto: ["car", "truck"], scooter: ["parcels", "truck"], parcels: ["truck"], pot: ["tiffin"],
  board: ["books"], laptop: ["desk"], ledger: ["receipt"], desk: ["receipt"], mirror: ["dryer"], sewing: ["threads"], gate: ["torch"], clapper: ["camera"],
};
/** Words in a title that name one of those pictures. */
const SAYS: [RegExp, SceneName][] = [
  [/tank|motor|pump|bore/i, "tank"], [/bath|shower|geyser/i, "shower"], [/sink|kitchen|basin/i, "sink"], [/\bfans?\b/i, "fan"], [/switch|wiring|socket|board/i, "switch"],
  [/chair|sofa|table|furniture/i, "chair"], [/\b(car|cab|taxi)s?\b/i, "car"], [/truck|lorry|tempo|\bvan\b/i, "truck"], [/tiffin|lunch/i, "tiffin"],
];
// A post keeps its picture from the list to its own page.
const picked = new Map<string, SceneName>();

/** The picture of one post or profile: what its title names, else one of its trade's pictures by id. */
export function pictureFor(id: string, base: SceneName, title = ""): SceneName {
  const kept = picked.get(id);
  if (kept) return kept;
  const all = [base, ...(MORE[base] ?? [])];
  const said = SAYS.find(([re, name]) => all.includes(name) && re.test(title));
  if (said) return said[1];
  let h = 0;
  for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return all[h % all.length];
}

/** Give a list its pictures so that no two neighbours match (when their trade has more than one). */
export function spreadPictures(list: { id: string; base: SceneName; title?: string }[]): void {
  let before: SceneName | undefined;
  for (const { id, base, title } of list) {
    let name = pictureFor(id, base, title);
    if (name === before && !picked.has(id)) name = [base, ...(MORE[base] ?? [])].find((x) => x !== before) ?? name;
    picked.set(id, name);
    before = name;
  }
}

/** The small object of a trade, for a tile (made with the scenes, on its own). */
export function TradeArt({ name }: { name: IconArt }) {
  // eslint-disable-next-line @next/next/no-img-element -- fixed small pictures
  return <img className="vy-trade-art" src={`${BASE_PATH}/art/i-${name}.webp`} width={192} height={192} alt="" loading="lazy" decoding="async" draggable={false} />;
}

export default function Scene({ name, className = "" }: { name: SceneName; className?: string }) {
  // eslint-disable-next-line @next/next/no-img-element -- fixed small pictures, already at their size
  return <img className={`vy-scene ${className}`} src={`${BASE_PATH}/art/${name}.webp`} width={560} height={384} alt="" aria-hidden="true" loading="lazy" decoding="async" draggable={false} />;
}
