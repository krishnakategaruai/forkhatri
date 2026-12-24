import {
  Apple, Banknote, BookOpen, Brain, BriefcaseBusiness, Building2, Clapperboard, Compass, Cpu, Dumbbell, Factory, FlaskConical, Hammer,
  HeartPulse, House, Laptop, MapPinned, Palette, Scale, Sprout, Truck, TrendingUp, UserRound, UsersRound, UtensilsCrossed, type LucideIcon,
} from "lucide-react";

/** One line icon per area of advice, by the area's id. New areas fall back to the compass. */
const ICON: Record<string, LucideIcon> = {
  business: Building2, career: BriefcaseBusiness, freelancing: Laptop, technology: Cpu, agriculture: Sprout, education: BookOpen,
  legal: Scale, finance: Banknote, investment: TrendingUp, health: HeartPulse, "mental-health": Brain, nutrition: Apple, fitness: Dumbbell,
  architecture: Building2, property: House, design: Palette, media: Clapperboard, travel: MapPinned, trades: Hammer, manufacturing: Factory,
  logistics: Truck, food: UtensilsCrossed, personal: UserRound, community: UsersRound, science: FlaskConical,
};

export function AreaIcon({ id, size = 20 }: { id: string; size?: number }) {
  const Icon = ICON[id] ?? Compass;
  return <Icon size={size} strokeWidth={1.6} aria-hidden />;
}

/** Each area keeps one colour everywhere it appears (`.hue-0` to `.hue-5` in globals.css). */
const HUE: Record<string, number> = {
  business: 1, career: 4, freelancing: 3, technology: 4, agriculture: 5, education: 1, legal: 3, finance: 0, investment: 1, health: 2, "mental-health": 3, nutrition: 5, fitness: 2,
  architecture: 4, property: 2, design: 3, media: 2, travel: 5, trades: 1, manufacturing: 4, logistics: 1, food: 2, personal: 0, community: 3, science: 4,
};
export function areaHue(id: string | undefined): string {
  if (!id) return "hue-0";
  const known = HUE[id];
  if (known !== undefined) return `hue-${known}`;
  let h = 0;
  for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return `hue-${h % 6}`;
}
