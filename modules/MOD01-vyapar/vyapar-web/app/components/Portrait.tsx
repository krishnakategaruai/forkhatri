"use client";
// The picture at the top of a person's or a business's tile: who, and what they
// do (owner, 25 Dec 2026). Their own photo fills it, with a small object of their
// work on its corner. Without a photo the work itself is the big picture, and a
// person also has the first letter of their name.
import Face from "./Face";
import Scene, { pictureFor, sceneFor, spreadPictures, TradeArt } from "./art/Scene";
import { cardVisual, categoryVisual, railCategory } from "./discover/trades";

/** Tiles beside each other never share a colour. */
const TONES = ["teal", "amber", "plum", "sky", "green", "indigo"] as const;
export const toneAt = (index: number) => TONES[index % TONES.length];

type Who = { id: string; kind: string; skills: readonly string[] };
const baseOf = (w: Who) => sceneFor(w.skills, railCategory, w.kind);
/** Give a list of people its pictures, so neighbours in the same trade differ. */
export const spreadPortraits = (list: Who[]) => spreadPictures(list.map((w) => ({ id: w.id, base: baseOf(w) })));

export default function Portrait({ id, kind, name, photo, skills }: Who & { name: string; photo?: string | null }) {
  if (photo) {
    const work = cardVisual(skills, "");
    // Category slugs arrive when there are no skills; with neither, there is no work to show.
    const art = work.art === "case" ? categoryVisual(skills[0]).art : work.art;
    return (
      <span className="vy-portrait" data-photo="">
        <Face name={name} photo={photo} />
        {skills.length > 0 && <span className="vy-portrait-work" aria-hidden="true"><TradeArt name={art} /></span>}
      </span>
    );
  }
  return (
    <span className="vy-portrait" data-kind={kind}>
      <Scene name={pictureFor(id, baseOf({ id, kind, skills }))} />
      {kind !== "business" && <Face name={name} />}
    </span>
  );
}
