"use client";

// The composer's first screen. [24 Dec 2026] One box, one button right under
// it, then four other ways in as equal tiles (talk, photo, paste, form). They
// used to be five buttons of different weights above and below the box, with
// the main one grey and off the screen. Presentational: the page runs the AI
// calls.
import { useRef, useState } from "react";
import { Bike, Briefcase, Calculator, Camera, ClipboardPaste, Laptop, Mic, Sparkles, SquarePen, Wrench, type LucideIcon } from "lucide-react";
import { useTranslation } from "react-i18next";
import VoiceInput, { appendSpoken } from "@/app/components/VoiceInput";
import { MAIN_KINDS, type PostKind } from "./draft";

const KIND_ICON: Partial<Record<PostKind, LucideIcon>> = { employment: Briefcase, freelance: Laptop, local_service: Wrench };
/** What each example is about: a rider, an accountant, a plumber. */
const EXAMPLE_ICON: Partial<Record<PostKind, LucideIcon>> = { employment: Bike, freelance: Calculator, local_service: Wrench };

export interface StartPanelProps {
  text: string;
  onText: (text: string) => void;
  kind: PostKind | null;
  onKind: (kind: PostKind | null) => void;
  busy: "draft" | "photo" | null;
  error: string | null;
  onDraft: (entry: "text" | "voice") => void;
  onPhoto: (file: File) => void;
  onManual: () => void;
  onLegacy: (mode: "share" | "upload") => void;
  /** A photo attached on this screen (kept with the post when it can't be read automatically). */
  attachedImage: string | null;
  attachedImageSrc: string | null;
  onRemoveImage: () => void;
  /** Did the current text come (at least partly) from the microphone? */
  spoken: boolean;
  onSpoken: () => void;
  /** Start the guided voice conversation (one question at a time). */
  onTalk: () => void;
}

export default function StartPanel(p: StartPanelProps) {
  const { t } = useTranslation("hiring");

  // Pressing the button with nothing written goes to the box and says so,
  // instead of sitting there grey.
  const [asked, setAsked] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);
  const empty = !p.text.trim();
  const write = () => {
    if (!empty) return p.onDraft(p.spoken ? "voice" : "text");
    setAsked(true);
    boxRef.current?.querySelector("textarea")?.focus();
  };
  const ways: { key: string; icon: LucideIcon; tint: string; title: string; body: string; run: () => void }[] = [
    { key: "talk", icon: Mic, tint: "indigo", title: t("composer.wayTalk"), body: t("composer.wayTalkBody"), run: p.onTalk },
    { key: "photo", icon: Camera, tint: "amber", title: t("composer.wayPhoto"), body: t("composer.wayPhotoBody"), run: () => document.getElementById("vy-photo-file")?.click() },
    { key: "paste", icon: ClipboardPaste, tint: "green", title: t("composer.wayPaste"), body: t("composer.wayPasteBody"), run: () => p.onLegacy("share") },
    { key: "form", icon: SquarePen, tint: "plum", title: t("composer.wayForm"), body: t("composer.wayFormBody"), run: p.onManual },
  ];

  return (
    <div className="vy-describe">
      <div className="vy-page-head">
        <h1>{t("composer.startTitle")}</h1>
        <p>{t("composer.startSubtitle")}</p>
      </div>

      <div className="vy-kinds" role="group" aria-label={t("fields.type")}>
        {MAIN_KINDS.map((k) => {
          const Icon = KIND_ICON[k] ?? Briefcase;
          return (
            <button key={k} type="button" aria-pressed={p.kind === k} onClick={() => p.onKind(p.kind === k ? null : k)}>
              <Icon size={20} strokeWidth={1.9} aria-hidden="true" />
              {t(`kinds.${k}`)}
            </button>
          );
        })}
      </div>

      <div className="vy-field" ref={boxRef}>
        <label className="vy-label" htmlFor="vy-describe">{t("composer.describeLabel")}</label>
        <VoiceInput
          fieldLabel={t("composer.describeLabel")}
          onConfirm={(spoken) => {
            p.onText(appendSpoken(p.text, spoken));
            p.onSpoken();
          }}
        >
          <textarea
            id="vy-describe"
            className="vy-textarea"
            rows={5}
            maxLength={6000}
            value={p.text}
            aria-invalid={asked && empty ? true : undefined}
            aria-describedby="vy-describe-hint"
            onChange={(e) => p.onText(e.target.value)}
            placeholder={t(`composer.describePlaceholder.${p.kind ?? "any"}`)}
          />
        </VoiceInput>
        <span id="vy-describe-hint" className={asked && empty ? "vy-error" : "vy-field-hint"} role={asked && empty ? "alert" : undefined}>
          {asked && empty ? t("composer.emptyBox") : t("composer.describeHint")}
        </span>
      </div>

      {p.attachedImage && (
        <div className="vy-card vy-card-nested vy-row" style={{ gap: 12, padding: 12, alignItems: "flex-start" }}>
          {p.attachedImageSrc && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={p.attachedImageSrc} alt="" style={{ width: 72, height: 72, objectFit: "cover", borderRadius: 12, flex: "0 0 72px" }} />
          )}
          <div className="vy-stack" style={{ gap: 4, flex: 1 }}>
            <strong style={{ color: "var(--text-primary)", fontSize: 14 }}>{t("composer.photoAttached")}</strong>
            <span className="vy-field-hint">{t("composer.photoAttachedHint")}</span>
          </div>
          <button type="button" className="vy-btn vy-btn-ghost" onClick={p.onRemoveImage}>
            {t("composer.removePhoto")}
          </button>
        </div>
      )}

      {p.busy ? (
        <div className="vy-stack" style={{ gap: 8 }} aria-busy="true" role="status">
          <span className="vy-voice-status">
            <span className="vy-voice-dot" aria-hidden="true" /> {p.busy === "photo" ? t("composer.readingPhoto") : t("composer.drafting")}
          </span>
          <div className="vy-skeleton" style={{ height: 14, width: "70%" }} />
          <div className="vy-skeleton" style={{ height: 14, width: "45%" }} />
        </div>
      ) : (
        <button type="button" className="vy-btn vy-btn-primary vy-describe-go" onClick={write}>
          <Sparkles size={18} strokeWidth={2} aria-hidden="true" />
          {t("composer.draftIt")}
        </button>
      )}
      {p.error && <p className="vy-error" role="alert">{p.error}</p>}

      {empty && (
        <div className="vy-examples">
          <span className="vy-field-hint">{t("composer.tryExample")}</span>
          {(p.kind ? [p.kind] : MAIN_KINDS).map((k) => {
            const Icon = EXAMPLE_ICON[k] ?? Briefcase;
            return (
              <button key={k} type="button" onClick={() => p.onText(t(`composer.examples.${k}`))}>
                <Icon size={18} strokeWidth={1.9} aria-hidden="true" />
                <span>{t(`composer.examples.${k}`)}</span>
              </button>
            );
          })}
        </div>
      )}

      <section className="vy-ways" aria-labelledby="other-ways">
        <h2 id="other-ways">{t("composer.otherWays")}</h2>
        <div>
          {ways.map(({ key, icon: Icon, tint, title, body, run }) => (
            <button key={key} type="button" disabled={p.busy !== null} onClick={run}>
              <span className={`vy-trade-tile vy-trade-${tint}`} aria-hidden="true"><Icon size={22} strokeWidth={1.9} /></span>
              <strong>{title}</strong>
              <small>{body}</small>
            </button>
          ))}
        </div>
        <input
          id="vy-photo-file"
          type="file"
          accept="image/*,.pdf"
          hidden
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (f) p.onPhoto(f);
          }}
        />
      </section>
    </div>
  );
}
