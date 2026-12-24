// One lit 3D object for a kind of work (public/art/<name>.webp, no background, so
// it stands on any tint), sized by its box. Decoration: the words beside it always
// say the same thing, so it is hidden from screen readers.
// Made by docs/start-film/things.py; a new name needs a picture from there.
import { BASE_PATH } from "@/lib/base-path";

export type SceneName =
  | "auto" | "board" | "build" | "bulb" | "cake" | "camera" | "chai" | "clean" | "clinic" | "cool" | "gate" | "laptop" | "ledger" | "loud" | "mirror"
  | "paint" | "parcels" | "party" | "phone" | "plan" | "plant" | "pot" | "scales" | "scooter" | "sewing" | "shop" | "shut" | "tap" | "tools" | "wood";

const BY_CATEGORY: Record<string, SceneName> = {
  accounting_tax: "ledger", automotive: "auto", beauty_personal_care: "mirror", design_architecture: "plan", logistics: "scooter", education: "board",
  events: "party", food_catering: "pot", handicraft: "paint", health_wellness: "plant", healthcare: "clinic", home_repair: "tools",
  hospitality_housekeeping: "clean", legal: "scales", manufacturing_labour: "build", marketing: "loud", office_admin: "ledger", media_photo: "camera",
  printing: "plan", sales_telecalling: "phone", software_it: "laptop", textiles_retail: "shop",
};
const BY_SKILL: Record<string, SceneName> = {
  plumbing: "tap", borewell_motor: "tap", electrical: "bulb", painter: "paint", carpenter: "wood", ac_technician: "cool", mason: "build", tile_fitter: "build",
  driver: "auto", packer: "parcels", cook: "pot", home_food: "pot", bakery: "cake", cakes: "cake", gardener: "plant", security_guard: "gate",
  tailoring: "sewing", counter_sales: "shop", kirana_store: "shop", shop_helper: "shop", wholesale: "parcels", video_editing: "camera", graphic_designer: "plan",
};

/** The scene for a post or profile: its first skill that has one, else its category's, else by type. */
export function sceneFor(skills: readonly string[] | undefined, categoryOf: (slug: string) => string | null, type?: string): SceneName {
  for (const s of skills ?? []) {
    const hit = BY_SKILL[s] ?? BY_CATEGORY[s] ?? BY_CATEGORY[categoryOf(s) ?? ""];
    if (hit) return hit;
  }
  return type === "business" ? "shop" : type === "freelance" ? "laptop" : type === "training" ? "board" : type === "community" ? "party" : type === "local_service" ? "tools" : "ledger";
}

export default function Scene({ name, className = "" }: { name: SceneName; className?: string }) {
  // eslint-disable-next-line @next/next/no-img-element -- fixed small pictures, already at their size
  return <img className={`vy-scene ${className}`} src={`${BASE_PATH}/art/${name}.webp`} width={560} height={384} alt="" aria-hidden="true" loading="lazy" decoding="async" draggable={false} />;
}
