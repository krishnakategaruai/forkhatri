"use client";
// The member's photo on "You": tap the picture to add or change it. The photo is
// cropped square and shrunk here, on the phone, so it uploads fast and the
// camera's own data (where it was taken) never leaves the phone.
// A photo added here belongs to Vyapar. The member sees it first, and a ticked box
// asks to use it on the ForKhatri account too; an account that already has a photo
// offers that one (owner, 25 Dec 2026).
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Camera } from "lucide-react";
import Face from "@/app/components/Face";
import Sheet from "@/app/components/respond/Sheet";
import { useSdk } from "@/lib/sdk/react";
import { errorText } from "@/app/hooks/trade";

const SIDE = 640;

async function square(file: Blob): Promise<File> {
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

  const [account, setAccount] = useState<{ available: boolean; photo: string | null }>({ available: false, photo: null });
  const [pick, setPick] = useState<{ file: File; url: string } | null>(null);
  const [offer, setOffer] = useState(false);
  const [share, setShare] = useState(false); // consent is never ticked in advance

  useEffect(() => {
    if (!canEdit) return;
    let gone = false;
    // Nothing is offered when ForKhatri does not answer: adding a photo here still works.
    sdk.uploads.accountPhoto().then((a) => !gone && setAccount(a), () => undefined);
    return () => {
      gone = true;
    };
  }, [sdk, canEdit]);

  const pickUrl = pick?.url;
  useEffect(() => () => void (pickUrl && URL.revokeObjectURL(pickUrl)), [pickUrl]);

  if (!canEdit) return <Face name={name} photo={photo} />;

  async function run(work: () => Promise<string>) {
    setBusy(true);
    setNote(null);
    try {
      const done = await work();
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
    setNote(null);
    setShare(true);
    setOffer(false);
    setPick({ file: small, url: URL.createObjectURL(small) });
  }

  function save() {
    if (!pick) return;
    const file = pick.file;
    const both = account.available && share;
    setPick(null);
    void run(async () => {
      const { shared } = await sdk.uploads.setPhoto(file, both);
      if (shared) setAccount(await sdk.uploads.accountPhoto());
      return t(shared === null ? "profile:photo.saved" : shared ? "profile:photo.savedBoth" : "profile:photo.savedHereOnly");
    });
  }

  function takeAccountPhoto() {
    setOffer(false);
    void run(async () => {
      await sdk.uploads.setPhoto(await square(await (await fetch(account.photo!)).blob()));
      return t("profile:photo.saved");
    });
  }

  const openFiles = () => input.current?.click();
  const start = () => (account.photo ? setOffer(true) : openFiles());

  const label = photo ? t("profile:photo.change") : t("profile:photo.add");
  return (
    <>
      <button type="button" className="vy-photo-btn" aria-label={label} aria-busy={busy} disabled={busy} onClick={start}>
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
        <button type="button" className="vy-link-btn" disabled={busy} onClick={start}>{busy ? t("profile:photo.saving") : label}</button>
        {photo && !busy && <button type="button" className="vy-link-btn" onClick={() => void run(async () => (await sdk.uploads.removePhoto(), t("profile:photo.removed")))}>{t("profile:photo.remove")}</button>}
        <span role="status" className={note?.bad ? "vy-error" : "vy-muted"}>{note?.text}</span>
      </div>
      {offer && account.photo && (
        <Sheet title={t("profile:photo.sheetTitle")} onClose={() => setOffer(false)}>
          <div className="vy-photo-sheet">
            {/* eslint-disable-next-line @next/next/no-img-element -- a small picture already in memory */}
            <img src={account.photo} alt="" width={148} height={148} />
            <p className="vy-muted">{t("profile:photo.accountHas")}</p>
            <button type="button" className="vy-btn vy-btn-primary" onClick={takeAccountPhoto}>{t("profile:photo.useAccount")}</button>
            <button type="button" className="vy-btn vy-btn-secondary" onClick={openFiles}>{t("profile:photo.chooseOther")}</button>
          </div>
        </Sheet>
      )}
      {pick && (
        <Sheet title={t("profile:photo.sheetTitle")} onClose={() => setPick(null)}>
          <div className="vy-photo-sheet">
            {/* eslint-disable-next-line @next/next/no-img-element -- a small picture already in memory */}
            <img src={pick.url} alt="" width={148} height={148} />
            <p className="vy-muted">{t("profile:photo.previewHelp")}</p>
            {account.available && (
              <label className="vy-photo-share">
                <input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} />
                <span>
                  <strong>{t("profile:photo.alsoAccount")}</strong>
                  <small>{t("profile:photo.alsoAccountHelp")}</small>
                </span>
              </label>
            )}
            <button type="button" className="vy-btn vy-btn-primary" onClick={save}>{t("profile:photo.save")}</button>
            <button type="button" className="vy-btn vy-btn-ghost" onClick={openFiles}>{t("profile:photo.chooseOther")}</button>
          </div>
        </Sheet>
      )}
    </>
  );
}
