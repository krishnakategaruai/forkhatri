// One drawing from scenes.tsx, sized by its box. Decoration: the words beside it
// always say the same thing, so it is hidden from screen readers.
import { SCENES, type SceneName } from "./scenes";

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
  return (
    <svg className={`vy-scene ${className}`} viewBox="0 0 160 110" fill="none" stroke="var(--art-ink)" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      <path d="M2 100h156" />
      {SCENES[name]}
    </svg>
  );
}
