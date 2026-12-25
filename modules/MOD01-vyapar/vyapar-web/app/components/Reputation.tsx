"use client";

// [TR028] Contextual reputation display (FR28) and [TR029] the subject's
// one action on a review — Dispute (FR29).
// ReputationLine: counts and top tags only, never a score or stars; below 3
// interactions it reads "New on Vyapar" with no negative styling; "Responds
// in ~X" from FR23; disputed reviews appear only as "N under review".
// ReviewList [25 Dec 2026]: how many recommend and what they say most, then the
// reviews. Being hired and hiring are two different things to be good at, so when
// a person has both they stand under two tabs, never in one number. The review's
// subject may answer once in public, or dispute; there is deliberately no
// edit/hide control for the subject anywhere (SP029).
// Traces to: FR28, FR29, TR028, TR029, UX16, UX07
import { useEffect, useState } from "react";
import { CornerDownRight, ThumbsDown, ThumbsUp } from "lucide-react";
import { useTranslation } from "react-i18next";
import { ApiError, type Reputation as SdkReputation } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";
// [FE2] Indian date order ("31 Aug 2026"), never the US "8/31/2026"
import { formatDate } from "@/lib/format";
import Face from "@/app/components/Face";
import GoButton from "@/app/components/GoButton";

// [IMP38] The wire type now lives in lib/sdk; kept here as an alias-compatible
// interface so existing imports of `Reputation` from this file keep working.
export interface Reputation extends SdkReputation {
  interactions: number;
  recommends: number;
  top_tags: string[];
  under_review: number;
  response_minutes: number | null;
  new_on_vyapar: boolean;
}

interface ReviewRow {
  id: string;
  recommend: boolean;
  tags: string[];
  comment: string | null;
  created_at: string;
  state: string;
  author_first_name: string | null;
  is_subject: boolean;
  is_author: boolean;
  disputed: boolean;
  subject_role: "worker" | "hirer" | "partner" | null;
  work_title: string | null;
  reply: string | null;
  replied_at: string | null;
  can_reply: boolean;
}

const DISPUTE_REASONS = ["retaliation", "manipulation", "not_the_interaction", "abusive"] as const;

export function useReputationText() {
  const { t } = useTranslation(["reviews"]);
  return (rep: Reputation | null | undefined): string => {
    if (!rep) return "";
    const parts: string[] = [];
    if (rep.new_on_vyapar) {
      parts.push(t("reviews:newOnVyapar"));
    } else {
      parts.push(t("reviews:counts", { n: rep.interactions, m: rep.recommends }));
      if (rep.top_tags.length > 0) {
        parts.push(rep.top_tags.map((tag) => t(`reviews:tag.${tag}` as "tag.on_time", { defaultValue: tag })).join(", "));
      }
    }
    if (rep.response_minutes != null) {
      const m = rep.response_minutes;
      // [Grammar bug fix] "Responds in ~1 days" — English (and Hindi/Telugu
      // day-count wording) needs the singular form at n=1; picking the key
      // explicitly here avoids relying on i18next's plural-suffix machinery
      // that this catalog was never wired for.
      const days = Math.round(m / 1440);
      const time =
        m < 60
          ? t("reviews:minutes", { n: Math.max(1, m) })
          : m < 1440
            ? t("reviews:hours", { n: Math.round(m / 60) })
            : days === 1
              ? t("reviews:oneDay")
              : t("reviews:days", { n: days });
      parts.push(t("reviews:respondsIn", { time }));
    }
    if (rep.under_review > 0) parts.push(t("reviews:underReview", { count: rep.under_review }));
    return parts.join(" · ");
  };
}

export function ReputationLine({ rep }: { rep: Reputation | null | undefined }) {
  const text = useReputationText()(rep);
  if (!text) return null;
  return <p className="vy-muted" style={{ marginTop: 6 }}>{text}</p>;
}

/** The numbers a person checks first, each under its own word: "3 of 3 recommend them", "1 day usual reply". */
export function ReputationFacts({ rep }: { rep: Reputation | null | undefined }) {
  const { t } = useTranslation(["reviews"]);
  if (!rep) return null;
  const m = rep.response_minutes;
  const days = m == null ? 0 : Math.round(m / 1440);
  const time = m == null ? null : m < 60 ? t("reviews:minutes", { n: Math.max(1, m) }) : m < 1440 ? t("reviews:hours", { n: Math.round(m / 60) }) : days === 1 ? t("reviews:oneDay") : t("reviews:days", { n: days });
  const share = !rep.new_on_vyapar && rep.interactions > 0 ? t("reviews:factShare", { m: rep.recommends, n: rep.interactions }) : null;
  if (!share && !time) return <p className="vy-muted">{t("reviews:newOnVyapar")}</p>;
  return (
    <dl className="vy-repfacts">
      {share && <div><dd>{share}</dd><dt>{t("reviews:factRecommend")}</dt></div>}
      {time && <div><dd>{time}</dd><dt>{t("reviews:factReply")}</dt></div>}
    </dl>
  );
}

export function TagLabels({ tags, counts }: { tags: string[]; counts?: Record<string, number> }) {
  const { t } = useTranslation("reviews");
  if (tags.length === 0) return null;
  return (
    <ul className="vy-rev-labels">
      {tags.map((tag) => (
        <li key={tag}>
          {t(`tag.${tag}` as "tag.on_time", { defaultValue: tag })}
          {counts && counts[tag] > 1 && <b>{counts[tag]}</b>}
        </li>
      ))}
    </ul>
  );
}

const FIRST = 3;

/** How many recommend, and the words people pick most. A share only once there are three. */
function Summary({ rows }: { rows: ReviewRow[] }) {
  const { t } = useTranslation("reviews");
  const open = rows.filter((r) => r.state === "published");
  if (open.length === 0) return null;
  const yes = open.filter((r) => r.recommend).length;
  const counts: Record<string, number> = {};
  for (const tag of open.flatMap((r) => r.tags)) counts[tag] = (counts[tag] ?? 0) + 1;
  const top = Object.keys(counts).sort((a, b) => counts[b] - counts[a]).slice(0, 5);
  return (
    <div className="vy-rev-summary">
      {open.length < 3 ? (
        <p className="vy-muted">{t("soFar", { count: open.length })}</p>
      ) : (
        <>
          <p className="vy-rev-big"><ThumbsUp size={24} strokeWidth={2} aria-hidden="true" /> {t("bigShare", { m: yes, n: open.length })}</p>
          <div className="vy-rev-bar" aria-hidden="true"><span style={{ width: `${(100 * yes) / open.length}%` }} /></div>
        </>
      )}
      {open.length >= 3 && <TagLabels tags={top} counts={counts} />}
    </div>
  );
}

export function ReviewList({ listingId }: { listingId: string }) {
  const { t, i18n } = useTranslation(["reviews", "common"]);
  const sdk = useSdk();
  const [rows, setRows] = useState<ReviewRow[] | null>(null);
  const [tab, setTab] = useState<"work" | "hirer">("work");
  const [all, setAll] = useState(false);
  const [open, setOpen] = useState<{ id: string; what: "reply" | "dispute" } | null>(null);
  const [reply, setReply] = useState("");
  const [reason, setReason] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  function load() {
    return sdk.listings.reviews<ReviewRow[]>(listingId).then(setRows);
  }

  useEffect(() => {
    queueMicrotask(() => void load().catch(() => setRows([])));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [listingId, sdk, i18n.language]);

  function show(next: typeof open) {
    setOpen(next);
    setReason(null);
    setReply("");
    setNotice(null);
  }

  async function send(work: () => Promise<unknown>, done: string) {
    setBusy(true);
    setNotice(null);
    try {
      await work();
      setOpen(null);
      setNotice(done);
      await load();
    } catch (e) {
      setNotice(e instanceof ApiError ? String(e.detail) : t("common:state.somethingWentWrong"));
    } finally {
      setBusy(false);
    }
  }

  if (rows === null) return null;
  const asHirer = rows.filter((r) => r.subject_role === "hirer");
  const asWorker = rows.filter((r) => r.subject_role !== "hirer");
  const both = asHirer.length > 0 && asWorker.length > 0;
  const shown = both ? (tab === "hirer" ? asHirer : asWorker) : rows;

  return (
    <section className="vy-stack vy-rev-list" aria-labelledby="reviews-title">
      <h2 id="reviews-title" className="vy-section-title">{t(!both && asHirer.length > 0 ? "reviews:fromWorkers" : "reviews:sectionTitle")}</h2>
      {rows.length === 0 && <p className="vy-muted">{t("reviews:empty")}</p>}
      {both && (
        <div className="vy-segmented" role="tablist" aria-label={t("reviews:sectionTitle")}>
          {(["work", "hirer"] as const).map((k) => (
            <button key={k} type="button" role="tab" aria-selected={tab === k} data-active={tab === k || undefined} onClick={() => { setTab(k); setAll(false); }}>
              {t(k === "work" ? "reviews:tabWork" : "reviews:tabHirer", { n: k === "work" ? asWorker.length : asHirer.length })}
            </button>
          ))}
        </div>
      )}
      {rows.length > 0 && <Summary rows={shown} />}
      {notice && <p className="vy-muted" role="status">{notice}</p>}
      {(all ? shown : shown.slice(0, FIRST)).map((r) => {
        const Thumb = r.recommend ? ThumbsUp : ThumbsDown;
        const mine = open?.id === r.id ? open.what : null;
        return (
          <article key={r.id} className="vy-say" data-yes={r.recommend || undefined}>
            <div className="vy-say-bubble">
              <span className="vy-rev-verdict" data-yes={r.recommend || undefined}>
                <Thumb size={16} strokeWidth={2.1} aria-hidden="true" /> {t(r.recommend ? "reviews:recommends" : "reviews:doesNotRecommend")}
              </span>
              {r.comment && <p>{r.comment}</p>}
              {r.tags.length > 0 && <p className="vy-say-tags">{r.tags.map((tag) => t(`reviews:tag.${tag}` as "tag.on_time", { defaultValue: tag })).join(", ")}</p>}
            </div>
            <header>
              <Face name={r.author_first_name} />
              <div>
                <strong>{r.author_first_name ?? t("reviews:formerMember")}</strong>
                <span className="vy-muted">{t("reviews:afterWork", { date: formatDate(r.created_at, i18n.language) })}</span>
              </div>
            </header>
            {r.state === "disputed" && <span className="vy-badge vy-badge-member-provided">{t("reviews:chipUnderReview")}</span>}
            {r.state === "hidden" && <span className="vy-badge vy-badge-member-provided">{t("reviews:chipHidden")}</span>}
            {r.work_title && <p className="vy-muted vy-rev-work">{r.work_title}</p>}
            {r.reply && (
              <div className="vy-rev-reply">
                <strong><CornerDownRight size={15} strokeWidth={2.2} aria-hidden="true" /> {t("reviews:replyBy")}</strong>
                <p>{r.reply}</p>
              </div>
            )}
            {r.is_subject && !mine && (r.can_reply || (r.state === "published" && !r.disputed)) && (
              <div className="vy-rev-acts">
                {r.can_reply && <button type="button" className="vy-btn vy-btn-secondary" onClick={() => show({ id: r.id, what: "reply" })}>{t("reviews:reply.open")}</button>}
                {r.state === "published" && !r.disputed && <button type="button" className="vy-btn vy-btn-ghost" onClick={() => show({ id: r.id, what: "dispute" })}>{t("reviews:dispute")}</button>}
              </div>
            )}
            {mine === "reply" && (
              <div className="vy-stack" style={{ gap: 10 }}>
                <label className="vy-field">
                  <span className="vy-label">{t("reviews:reply.label")}</span>
                  <textarea autoFocus className="vy-textarea" rows={3} maxLength={500} value={reply} onChange={(e) => setReply(e.target.value)} />
                  <span className="vy-muted vy-rev-count">{t("reviews:reply.help")}</span>
                </label>
                <div className="vy-rev-acts">
                  <GoButton className="vy-btn vy-btn-primary" why={reply.trim().length < 2 && t("reviews:reply.empty")} disabled={busy} onClick={() => send(() => sdk.reviews.reply(r.id, reply.trim()), t("reviews:reply.sent"))}>
                    {t("reviews:reply.send")}
                  </GoButton>
                  <button type="button" className="vy-btn vy-btn-ghost" onClick={() => show(null)}>{t("common:action.cancel")}</button>
                </div>
              </div>
            )}
            {mine === "dispute" && (
              <div className="vy-stack" style={{ gap: 10 }}>
                <p className="vy-muted" style={{ fontSize: 13 }}>{t("reviews:disputeHelp")}</p>
                <div className="vy-row" role="radiogroup" aria-label={t("reviews:dispute")} style={{ flexWrap: "wrap" }}>
                  {DISPUTE_REASONS.map((d) => (
                    <button key={d} type="button" role="radio" aria-checked={reason === d} className={reason === d ? "vy-chip vy-chip-selected" : "vy-chip"} onClick={() => setReason(d)}>
                      {t(`reviews:disputeReason.${d}` as "disputeReason.abusive")}
                    </button>
                  ))}
                </div>
                <div className="vy-rev-acts">
                  <GoButton className="vy-btn vy-btn-primary" why={!reason && t("common:disabled.chooseReason")} disabled={busy} onClick={() => send(() => sdk.reviews.dispute(r.id, { reason }), t("reviews:disputed"))}>
                    {t("reviews:disputeSubmit")}
                  </GoButton>
                  <button type="button" className="vy-btn vy-btn-ghost" onClick={() => show(null)}>{t("common:action.cancel")}</button>
                </div>
              </div>
            )}
          </article>
        );
      })}
      {!all && shown.length > FIRST && (
        <button type="button" className="vy-btn vy-btn-secondary" style={{ alignSelf: "flex-start" }} onClick={() => setAll(true)}>{t("reviews:seeAll", { n: shown.length })}</button>
      )}
    </section>
  );
}
