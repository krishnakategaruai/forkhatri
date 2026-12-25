"use client";
// Who this is, at a glance: a person is round (their own photo, else the first
// letter of their name, with their work beside it); a business is a square
// shopfront. Nothing else in Vyapar uses these two shapes.
import Face from "./Face";
import Scene, { pictureFor, sceneFor, TradeArt } from "./art/Scene";
import { cardVisual, categoryVisual, railCategory } from "./discover/trades";

export default function Portrait({ id, kind, name, photo, skills, categories = [] }: {
  id: string; kind: string; name: string; photo?: string | null; skills: readonly string[]; categories?: readonly string[];
}) {
  const known = cardVisual(skills, "");
  // The server sends category slugs when there are no skills.
  const visual = known.art === "case" ? categoryVisual(categories[0] ?? skills[0]) : known;
  if (kind === "business") {
    return (
      <span className={`vy-portrait vy-portrait-shop vy-artband vy-trade-${visual.family}`} aria-hidden={!photo || undefined}>
        {photo ? <Face name={name} photo={photo} /> : <Scene name={pictureFor(id, sceneFor(skills.length ? skills : categories, railCategory, kind))} />}
      </span>
    );
  }
  return (
    <span className="vy-portrait">
      <Face name={name} photo={photo} />
      <span className={`vy-portrait-work vy-trade-${visual.family}`} aria-hidden="true"><TradeArt name={visual.art} /></span>
    </span>
  );
}
