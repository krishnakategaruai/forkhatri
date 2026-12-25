"use client";

// [Design language 2026-09-29, §7–8] Trade visuals: every category and
// specialty of GET /v1/taxonomy/tree has its own icon (lucide-react, ISC
// licence; original line icons, no photos of people), placed on a tile
// tinted by its FAMILY of work. The tint carries meaning (hands-on, on the
// move, food and care, office and money, tech and media, learning and
// wellbeing), so the same plug the Electricians tile shows is the icon on
// every electrician card: a person who cannot read "Electrician" still
// matches the card to the tile. An unknown specialty falls back to its
// category's icon, and an unknown category to a briefcase — a tile is
// never empty.
import type { LucideIcon } from "lucide-react";
import {
  AirVent, Aperture, BookOpen, Box, Briefcase, BrickWall, Brush, Cake, Calculator, Camera, Car, CarFront, ChefHat,
  Clapperboard, CodeXml, Cog, Construction, DraftingCompass, Flame, FlaskConical, Flower2, Gavel, GraduationCap,
  Grid3x3, Hammer, HardHat, Headset, House, IndianRupee, Keyboard, Landmark, Megaphone, Newspaper, Package,
  PaintRoller, Palette, PartyPopper, PenTool, Printer, Receipt, Rocket, Scale, Scissors, Shield, Shirt, ShoppingBag,
  Sigma, Sparkles, SprayCan, Sprout, Stethoscope, Store, Syringe, Truck, UserRound, UtensilsCrossed, Wrench, Zap,
  Plug, Layers, Boxes, Presentation, PhoneCall, ConciergeBell, Leaf,
  CookingPot, Droplets, ShoppingBasket,
} from "lucide-react";

export type IconArt =
  | "ac" | "bagshop" | "basket" | "bricks" | "cake" | "calc" | "camera" | "cap" | "car" | "case" | "clean" | "cog" | "coins" | "draw" | "drop" | "film"
  | "flame" | "flask" | "gift" | "grid" | "hammer" | "hat" | "headset" | "helmet" | "house" | "laptop" | "leaf" | "lipstick" | "loud" | "medkit" | "palette"
  | "parcel" | "pen" | "plug" | "pot" | "printer" | "roller" | "scales" | "scissors" | "shield" | "shirt" | "shop" | "tap" | "truck";

export type Family = "amber" | "sky" | "green" | "indigo" | "plum" | "teal";

export interface Visual {
  icon: LucideIcon;
  /** Its small 3D object (public/art/i-<art>.webp), for tiles of 40px and up. */
  art: IconArt;
  family: Family;
}

/** Category slug → icon and family. */
const CATEGORY: Record<string, Visual> = {
  accounting_tax: { icon: Calculator, art: "calc", family: "indigo" },
  automotive: { icon: Car, art: "car", family: "amber" },
  beauty_personal_care: { icon: Sparkles, art: "lipstick", family: "teal" },
  design_architecture: { icon: DraftingCompass, art: "draw", family: "plum" },
  logistics: { icon: Truck, art: "truck", family: "sky" },
  education: { icon: GraduationCap, art: "cap", family: "teal" },
  events: { icon: PartyPopper, art: "gift", family: "teal" },
  food_catering: { icon: UtensilsCrossed, art: "pot", family: "green" },
  handicraft: { icon: Palette, art: "palette", family: "amber" },
  health_wellness: { icon: Leaf, art: "leaf", family: "teal" },
  healthcare: { icon: Stethoscope, art: "medkit", family: "green" },
  home_repair: { icon: Wrench, art: "cog", family: "amber" },
  hospitality_housekeeping: { icon: ConciergeBell, art: "clean", family: "green" },
  legal: { icon: Gavel, art: "scales", family: "indigo" },
  manufacturing_labour: { icon: HardHat, art: "helmet", family: "amber" },
  marketing: { icon: Megaphone, art: "loud", family: "plum" },
  office_admin: { icon: Briefcase, art: "case", family: "indigo" },
  media_photo: { icon: Camera, art: "camera", family: "plum" },
  printing: { icon: Printer, art: "printer", family: "amber" },
  sales_telecalling: { icon: Headset, art: "headset", family: "indigo" },
  software_it: { icon: CodeXml, art: "laptop", family: "plum" },
  textiles_retail: { icon: Shirt, art: "shirt", family: "teal" },
};

/** Specialty slug → [icon, category, small object]. The family always comes from the category. */
const SPECIALTY: Record<string, [LucideIcon, string, IconArt]> = {
  accountant: [Calculator, "accounting_tax", "calc"],
  accounting: [Sigma, "accounting_tax", "calc"],
  gst_filing: [Receipt, "accounting_tax", "coins"],
  tax: [IndianRupee, "accounting_tax", "coins"],
  car_repair: [CarFront, "automotive", "car"],
  mechanic: [Cog, "automotive", "cog"],
  beautician: [Sparkles, "beauty_personal_care", "lipstick"],
  architecture: [DraftingCompass, "design_architecture", "draw"],
  interior_design: [House, "design_architecture", "house"],
  delivery: [Package, "logistics", "parcel"],
  driver: [Car, "logistics", "car"],
  packer: [Boxes, "logistics", "parcel"],
  mathematics: [Sigma, "education", "calc"],
  teacher: [Presentation, "education", "cap"],
  tutoring: [BookOpen, "education", "cap"],
  events: [PartyPopper, "events", "gift"],
  bakery: [Cake, "food_catering", "cake"],
  catering: [UtensilsCrossed, "food_catering", "pot"],
  cakes: [Cake, "food_catering", "cake"],
  // [Start flow 2026-10, migration 032] trades real people named in the audit
  home_food: [CookingPot, "food_catering", "pot"],
  kirana_store: [Store, "textiles_retail", "shop"],
  borewell_motor: [Droplets, "home_repair", "drop"],
  shop_helper: [ShoppingBasket, "sales_telecalling", "basket"],
  handicraft: [Palette, "handicraft", "palette"],
  yoga: [Flower2, "health_wellness", "leaf"],
  lab_technician: [FlaskConical, "healthcare", "flask"],
  nurse: [Syringe, "healthcare", "medkit"],
  ac_technician: [AirVent, "home_repair", "ac"],
  carpenter: [Hammer, "home_repair", "hammer"],
  electrical: [Plug, "home_repair", "plug"],
  mason: [BrickWall, "home_repair", "bricks"],
  painter: [PaintRoller, "home_repair", "roller"],
  plumbing: [Wrench, "home_repair", "tap"],
  tile_fitter: [Grid3x3, "home_repair", "bricks"],
  cook: [ChefHat, "hospitality_housekeeping", "hat"],
  maid: [SprayCan, "hospitality_housekeeping", "clean"],
  gardener: [Sprout, "hospitality_housekeeping", "leaf"],
  housekeeping: [Brush, "hospitality_housekeeping", "clean"],
  security_guard: [Shield, "hospitality_housekeeping", "shield"],
  legal: [Scale, "legal", "scales"],
  property_law: [Landmark, "legal", "house"],
  labourer: [Construction, "manufacturing_labour", "helmet"],
  machine_operator: [Cog, "manufacturing_labour", "cog"],
  welder: [Flame, "manufacturing_labour", "flame"],
  content_writing: [Newspaper, "marketing", "pen"],
  digital_marketer: [Megaphone, "marketing", "loud"],
  social_media: [Layers, "marketing", "loud"],
  data_entry: [Keyboard, "office_admin", "laptop"],
  office_assistant: [Briefcase, "office_admin", "case"],
  receptionist: [UserRound, "office_admin", "headset"],
  graphic_designer: [PenTool, "media_photo", "pen"],
  photography: [Aperture, "media_photo", "camera"],
  video_editing: [Clapperboard, "media_photo", "film"],
  printing: [Printer, "printing", "printer"],
  counter_sales: [Store, "sales_telecalling", "shop"],
  field_sales: [ShoppingBag, "sales_telecalling", "bagshop"],
  sales: [ShoppingBag, "sales_telecalling", "bagshop"],
  telecaller: [PhoneCall, "sales_telecalling", "headset"],
  product_management: [Layers, "software_it", "grid"],
  python: [CodeXml, "software_it", "laptop"],
  react: [CodeXml, "software_it", "laptop"],
  software: [CodeXml, "software_it", "laptop"],
  startup: [Rocket, "software_it", "laptop"],
  tailoring: [Scissors, "textiles_retail", "scissors"],
  textiles: [Shirt, "textiles_retail", "shirt"],
  wholesale: [Box, "textiles_retail", "parcel"],
};

/** What a title says when its post names no skill we know ("Chaat bhandar chef"). */
const TITLE_SAYS: [RegExp, string][] = [
  [/\b(che(f|ft)|cook|halwai|kitchen (helper|staff))s?\b/i, "cook"], [/\b(cater|tiffin)/i, "catering"], [/\b(baker|cake)/i, "bakery"],
  [/\b(electrician|wiring|inverter)/i, "electrical"], [/\b(plumber|plumbing|tap leak|pipe)/i, "plumbing"], [/\b(carpenter|furniture)/i, "carpenter"],
  [/\bpaint(er|ing)\b/i, "painter"], [/\bmason/i, "mason"], [/\bac (repair|service|technician)/i, "ac_technician"], [/\b(driver|taxi|cab)\b/i, "driver"],
  [/\bdeliver/i, "delivery"], [/\b(packer|loading)/i, "packer"], [/\b(guard|watchman|security)/i, "security_guard"], [/\b(maid|cleaner|cleaning|housekeep)/i, "housekeeping"],
  [/\bgarden/i, "gardener"], [/\b(tailor|stitching|blouse)/i, "tailoring"], [/\b(beautician|salon|makeup|mehendi)/i, "beautician"], [/\b(tutor|teacher|tuition|classes)/i, "tutoring"],
  [/\b(accountant|gst|itr|tax(es)?\b|bookkeep)/i, "accounting"], [/\b(website|developer|software|app)\b/i, "software"], [/\b(photograph|videograph)/i, "photography"],
  [/\b(receptionist|office assistant)/i, "receptionist"], [/\btelecall/i, "telecaller"], [/\b(shop|store|counter) (helper|assistant|staff|boy)|\bsales(man|person)?\b/i, "shop_helper"], [/\bnurse/i, "nurse"],
];

/** The work a post is about: its own skills, else what its title says, else nothing.
 *  A wrong picture is worse than none, so an unknown post gets no picture. */
export function workOf(post: { required_capabilities?: readonly string[] | null; title: string; type?: string }): string[] {
  const known = (post.required_capabilities ?? []).filter((s) => SPECIALTY[s] || CATEGORY[s]);
  if (known.length) return known;
  const said = TITLE_SAYS.find(([re]) => re.test(post.title));
  return said ? [said[1]] : [];
}

/** Training and community posts have a picture of their own kind; other work needs a known trade. */
export function hasPicture(work: readonly string[], type: string): boolean {
  return work.length > 0 || type === "training" || type === "community";
}

const FALLBACK: Visual = { icon: Briefcase, art: "case", family: "indigo" };

export function categoryVisual(slug: string | null | undefined): Visual {
  return (slug && CATEGORY[slug]) || FALLBACK;
}

export function specialtyVisual(slug: string | null | undefined): Visual {
  const hit = slug ? SPECIALTY[slug] : undefined;
  if (!hit) return FALLBACK;
  return { icon: hit[0], art: hit[2], family: categoryVisual(hit[1]).family };
}

/** The visual for a card: its first known skill, else a type-based default. */
export function cardVisual(skills: readonly string[] | undefined, type: string): Visual {
  for (const s of skills ?? []) if (SPECIALTY[s]) return specialtyVisual(s);
  if (type === "freelance") return { icon: CodeXml, art: "laptop", family: "plum" };
  if (type === "training") return { icon: GraduationCap, art: "cap", family: "teal" };
  if (type === "community") return { icon: Zap, art: "gift", family: "teal" };
  if (type === "local_service") return { icon: Wrench, art: "cog", family: "amber" };
  return FALLBACK;
}

/**
 * The trade rail on Discover: the trades people look for most, as people
 * name them ("Electricians", "CA & tax"), each one a skill filter — a
 * specialty, or a whole category (every specialty in it). Labels are
 * explore:trades.<key> in en/hi/te.
 */
export interface RailTrade {
  key: string;
  art: IconArt;
  family: Family;
  /** A specialty slug, or `cat:<category slug>` for the whole category. */
  target: string;
}

const t = (key: string, target: string): RailTrade => {
  const v = target.startsWith("cat:") ? categoryVisual(target.slice(4)) : specialtyVisual(target);
  return { key, art: v.art, family: v.family, target };
};

/** The taxonomy category a rail target belongs to. */
export function railCategory(target: string): string | null {
  if (target.startsWith("cat:")) return target.slice(4);
  return SPECIALTY[target]?.[1] ?? null;
}

/**
 * [Critique N2] The rail, with the viewer's own categories first (in their
 * order; Accounting for a CA, Electricians for an electrician), the rest
 * in the usual order. Without categories it is unchanged.
 */
export function orderedRail(viewerCategories: readonly string[] | undefined): RailTrade[] {
  if (!viewerCategories || viewerCategories.length === 0) return RAIL_TRADES;
  const rank = (r: RailTrade) => {
    const i = viewerCategories.indexOf(railCategory(r.target) ?? "");
    return i < 0 ? viewerCategories.length : i;
  };
  return RAIL_TRADES.map((r, i) => [r, i] as const)
    .sort((a, b) => rank(a[0]) - rank(b[0]) || a[1] - b[1])
    .map(([r]) => r);
}

export const RAIL_TRADES: RailTrade[] = [
  t("electricians", "electrical"),
  t("plumbers", "plumbing"),
  t("delivery", "delivery"),
  t("drivers", "driver"),
  t("cooks", "cook"),
  t("housekeeping", "cat:hospitality_housekeeping"),
  t("security", "security_guard"),
  t("sales", "cat:sales_telecalling"),
  t("tailors", "tailoring"),
  t("beauticians", "beautician"),
  t("tutors", "cat:education"),
  t("caTax", "cat:accounting_tax"),
  t("developers", "cat:software_it"),
  t("designers", "cat:design_architecture"),
  t("media", "cat:media_photo"),
  t("office", "cat:office_admin"),
  t("carpenters", "carpenter"),
  t("painters", "painter"),
];
