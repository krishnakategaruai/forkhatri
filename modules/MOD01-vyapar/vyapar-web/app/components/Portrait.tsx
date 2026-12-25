"use client";
// The picture at the top of a person's or a business's tile. Their work stands
// in it; a person also has a round face (their own photo, else the first letter
// of their name). A business photo fills the whole picture.
import Face from "./Face";
import Scene, { pictureFor, sceneFor, spreadPictures } from "./art/Scene";
import { railCategory } from "./discover/trades";

/** Tiles beside each other never share a colour. */
const TONES = ["teal", "amber", "plum", "sky", "green", "indigo"] as const;
export const toneAt = (index: number) => TONES[index % TONES.length];

type Who = { id: string; kind: string; skills: readonly string[] };
const baseOf = (w: Who) => sceneFor(w.skills, railCategory, w.kind);
/** Give a list of people its pictures, so neighbours in the same trade differ. */
export const spreadPortraits = (list: Who[]) => spreadPictures(list.map((w) => ({ id: w.id, base: baseOf(w) })));

export default function Portrait({ id, kind, name, photo, skills }: Who & { name: string; photo?: string | null }) {
  const shopPhoto = kind === "business" && !!photo;
  return (
    <span className="vy-portrait" data-kind={kind}>
      {!shopPhoto && <Scene name={pictureFor(id, baseOf({ id, kind, skills }))} />}
      {(kind !== "business" || photo) && <Face name={name} photo={photo} />}
    </span>
  );
}
