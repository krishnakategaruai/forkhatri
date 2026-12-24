"use client";
// The member's photo on "You": tap the picture to add or change it. The photo is
// cropped square and shrunk here, on the phone, so it uploads fast and the
// camera's own data (where it was taken) never leaves the phone.
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Camera } from "lucide-react";
import Face from "@/app/components/Face";
import { useSdk } from "@/lib/sdk/react";
import { errorText } from "@/app/hooks/trade";

const SIDE = 640;

async function square(file: File): Promise<File> {
  const img = await createImageBitmap(file, { imageOrientation: "from-image" });
  const side = Math.min(img.width, img.height);
  const out = Math.min(SIDE, side);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = out;
  const g = canvas.getContext("2d")!;
  g.fillStyle = "#fff"; // a see-through PNG gets a white ground, not black
  g.fillRect(0, 0, out, out);
  // Faces are in the upper part of a standing photo, so the crop sits a little above the middle.
  g.drawImage(img, (img.width - side) / 2, (img.height - side) * 0.3, side, side, 0, 0, out, out);
  img.close();
  const blob = await new Promise<Blob | null>((done) => canvas.toBlob(done, "image/jpeg", 0.85));
  if (!blob) throw new Error("photo");
  return new File([blob], "photo.jpg", { type: "image/jpeg" });
}

export default function PhotoPicker({ name, photo, canEdit, onChanged }: { name: string; photo: string | null; canEdit: boolean; onChanged: () => Promise<void> }) {
  const { t } = useTranslation(["profile", "common"]);
  const sdk = useSdk();
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ text: string; bad?: boolean } | null>(null);

  if (!canEdit) return <Face name={name} photo={photo} />;

  async function run(work: () => Promise<unknown>, done: string) {
    setBusy(true);
    setNote(null);
    try {
      await work();
      await onChanged();
      setNote({ text: done });
    } catch (e) {
      setNote({ text: errorText(e, t("common:state.actionFailed")), bad: true });
    } finally {
      setBusy(false);
    }
  }

  async function choose(file: File | undefined) {
    if (!file) return;
    let small: File;
    try {
      small = await square(file);
    } catch {
      setNote({ text: t("profile:photo.notPhoto"), bad: true });
      return;
    }
    await run(() => sdk.uploads.setPhoto(small), t("profile:photo.saved"));
  }

  const label = photo ? t("profile:photo.change") : t("profile:photo.add");
  return (
    <>
      <button type="button" className="vy-photo-btn" aria-label={label} aria-busy={busy} disabled={busy} onClick={() => input.current?.click()}>
        <Face name={name} photo={photo} />
        <span className="vy-photo-cam" aria-hidden="true"><Camera size={14} strokeWidth={2.4} /></span>
      </button>
      <input
        ref={input}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        hidden
        onChange={(e) => {
          void choose(e.target.files?.[0]);
          e.target.value = ""; // the same file can be chosen again
        }}
      />
      <div className="vy-photo-tools">
        <button type="button" className="vy-link-btn" disabled={busy} onClick={() => input.current?.click()}>{busy ? t("profile:photo.saving") : label}</button>
        {photo && !busy && <button type="button" className="vy-link-btn" onClick={() => void run(() => sdk.uploads.removePhoto(), t("profile:photo.removed"))}>{t("profile:photo.remove")}</button>}
        <span role="status" className={note?.bad ? "vy-error" : "vy-muted"}>{note?.text}</span>
      </div>
    </>
  );
}
