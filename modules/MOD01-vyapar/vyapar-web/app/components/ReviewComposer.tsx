"use client";

// [TR027] The review after the work ends (FR27), in place on the contract, the
// conversation or the partnership; never a separate screen.
// [After the work, 25 Dec 2026] One tap answers the question; the words to pick
// from follow that answer and which side the other person was on (someone who
// worked for them is asked about pay, not about "quality work"). It says plainly
// that neither side sees the other's review until both are written or the 30 days
// end, and tells the person when the other has already written: both are what makes
// reviews honest and common on Upwork and Airbnb. Once open, both stand here.
// Shown only while the member holds an invite (the server is the gate).
// Traces to: FR27, TR027, UX16
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Check, EyeOff, MailOpen, ThumbsDown, ThumbsUp } from "lucide-react";
import { ApiError } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";
import { formatDate } from "@/lib/format";
import GoButton from "@/app/components/GoButton";
import { TagLabels } from "@/app/components/Reputation";

interface ReviewContent {
  recommend: boolean;
  tags: string[];
  comment: string | null;
}

interface InviteStatus {
  can_review: boolean;
  expires_at: string | null;
  already_reviewed: boolean;
  review_state: string | null;
  tags_positive: string[];
  tags_negative: string[];
  subject_name: string | null;
  subject_role: "worker" | "hirer" | "partner" | null;
  they_reviewed: boolean;
  revealed: boolean;
  my_review: ReviewContent | null;
  their_review: ReviewContent | null;
}

const MIN = 20;

function Written({ title, review }: { title: string; review: ReviewContent }) {
  const { t } = useTranslation("reviews");
  const Thumb = review.recommend ? ThumbsUp : ThumbsDown;
  return (
    <div className="vy-rev-written">
      <h3>{title}</h3>
      <p className="vy-rev-verdict" data-yes={review.recommend || undefined}>
        <Thumb size={18} strokeWidth={2} aria-hidden="true" /> {t(review.recommend ? "recommends" : "doesNotRecommend")}
      </p>
      <TagLabels tags={review.tags} />
      {review.comment && <p>{review.comment}</p>}
    </div>
  );
}

export default function ReviewComposer({ interactionKind, interactionId }: { interactionKind: "enquiry" | "partnership"; interactionId: string }) {
  const { t, i18n } = useTranslation(["reviews", "common"]);
  const sdk = useSdk();
  const [status, setStatus] = useState<InviteStatus | null>(null);
  const [recommend, setRecommend] = useState<boolean | null>(null);
  const [tags, setTags] = useState<string[]>([]);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [justSent, setJustSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // One key per form, so a double tap files one review.
  const [idempotencyKey] = useState(() => (typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : String(Date.now())));

  const load = useCallback(() => sdk.reviews.invite<InviteStatus>(interactionKind, interactionId).then(setStatus), [sdk, interactionKind, interactionId]);
  useEffect(() => {
    load().catch(() => setStatus(null));
  }, [load]);

  if (!status) return null;
  const name = status.subject_name ?? t("reviews:them");
  const until = status.expires_at ? formatDate(status.expires_at, i18n.language) : "";

  if (status.already_reviewed && status.my_review) {
    const waiting = !status.revealed && status.review_state === "published";
    return (
      <section className="vy-card vy-rev" aria-label={t("reviews:sectionTitle")}>
        {justSent && (
          <p className="vy-rev-done" role="status">
            <span aria-hidden="true"><Check size={20} strokeWidth={2.6} /></span>
            {t("reviews:composer.thanks")}
          </p>
        )}
        {status.review_state === "hidden" && <p className="vy-rev-note"><EyeOff size={17} strokeWidth={2} aria-hidden="true" /> {t("reviews:composer.checking")}</p>}
        {waiting && <p className="vy-rev-note"><EyeOff size={17} strokeWidth={2} aria-hidden="true" /> {t("reviews:composer.hiddenUntil", { name, date: until })}</p>}
        {status.their_review && <Written title={t("reviews:composer.aboutYou", { name })} review={status.their_review} />}
        <Written title={t("reviews:composer.yours", { name })} review={status.my_review} />
      </section>
    );
  }
  if (status.their_review) {
    return (
      <section className="vy-card vy-rev" aria-label={t("reviews:sectionTitle")}>
        <Written title={t("reviews:composer.aboutYou", { name })} review={status.their_review} />
      </section>
    );
  }
  if (!status.can_review) return null;

  const trimmed = comment.trim();
  const short = trimmed.length > 0 && trimmed.length < MIN;
  const choices = recommend === null ? [] : recommend ? status.tags_positive : status.tags_negative;

  function choose(yes: boolean) {
    if (yes === recommend) return;
    setRecommend(yes);
    setTags([]); // the words belong to the answer
  }

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      await sdk.reviews.create({ interaction_kind: interactionKind, interaction_id: interactionId, recommend, tags, comment: trimmed || undefined }, idempotencyKey);
      setJustSent(true);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? String(e.detail) : t("common:state.somethingWentWrong"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="vy-card vy-rev" aria-labelledby="review-question">
      <h2 id="review-question" className="vy-card-title">{t(`reviews:composer.ask.${status.subject_role ?? "worker"}`, { name })}</h2>
      {status.they_reviewed && (
        <p className="vy-rev-note" data-good>
          <MailOpen size={17} strokeWidth={2} aria-hidden="true" /> {t("reviews:composer.theyWrote", { name })}
        </p>
      )}
      <div className="vy-rev-choice" role="radiogroup" aria-labelledby="review-question">
        {([true, false] as const).map((yes) => {
          const Thumb = yes ? ThumbsUp : ThumbsDown;
          return (
            <button key={String(yes)} type="button" role="radio" aria-checked={recommend === yes} data-yes={yes || undefined} onClick={() => choose(yes)}>
              <Thumb size={26} strokeWidth={1.9} aria-hidden="true" />
              {t(yes ? "reviews:composer.yes" : "reviews:composer.no")}
            </button>
          );
        })}
      </div>

      {recommend !== null && (
        <div className="vy-rev-more" key={String(recommend)}>
          <fieldset className="vy-rev-tags">
            <legend>
              {t(recommend ? "reviews:composer.whatWell" : "reviews:composer.whatWrong")} <span className="vy-muted">{t("reviews:composer.upTo", { n: tags.length })}</span>
            </legend>
            {choices.map((tag) => {
              const on = tags.includes(tag);
              return (
                <button key={tag} type="button" role="checkbox" aria-checked={on} aria-disabled={!on && tags.length === 3} className={on ? "vy-chip vy-chip-selected" : "vy-chip"}
                  onClick={() => setTags((now) => (on ? now.filter((x) => x !== tag) : now.length < 3 ? [...now, tag] : now))}>
                  {on && <Check size={15} strokeWidth={2.6} aria-hidden="true" />}
                  {t(`reviews:tag.${tag}` as "tag.on_time", { defaultValue: tag })}
                </button>
              );
            })}
          </fieldset>
          <label className="vy-field">
            <span className="vy-label">{t("reviews:composer.comment")}</span>
            <textarea className="vy-textarea" rows={3} maxLength={500} value={comment} placeholder={t(`reviews:composer.hint.${recommend ? "good" : "bad"}`)} onChange={(e) => setComment(e.target.value)} />
            {short && <span className="vy-muted vy-rev-count" aria-live="polite">{t("reviews:composer.more", { count: MIN - trimmed.length })}</span>}
          </label>
          <p className="vy-rev-note"><EyeOff size={17} strokeWidth={2} aria-hidden="true" /> {t("reviews:composer.blind", { name, date: until })}</p>
          {error && <p className="vy-error" role="alert">{error}</p>}
          <GoButton className="vy-btn vy-btn-primary" why={short && t("reviews:composer.more", { count: MIN - trimmed.length })} disabled={busy} onClick={submit}>
            {t("reviews:composer.submit")}
          </GoButton>
        </div>
      )}
      {recommend === null && until && <p className="vy-muted vy-rev-count">{t("reviews:composer.closesOn", { date: until })}</p>}
    </section>
  );
}
