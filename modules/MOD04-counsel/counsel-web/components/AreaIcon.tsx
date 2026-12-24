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
