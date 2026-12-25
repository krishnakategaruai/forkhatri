"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { Avatar } from "@/components/Avatar";
import { getSession, type Session } from "@/lib/auth";
import { accept, decline, withdraw } from "@/lib/connections";
import { announceDecided, listDecisions, openSearchOf, type Decision } from "@/lib/decisions";
import { getContexts, relationKey } from "@/lib/homeCircle";

/* [Owner, 2026-09-21] "A profile request always gets a popup for the parent
 * and the candidate — mother, father, candidate — and any one can accept."
 *
 * Shown on every screen to the candidate and to each member of their circle
 * the server says may answer: a mother, father or guardian, or whoever made the
 * profile while no parent is in the circle. Other siblings and relatives see
 * requests on the Circle screen but do not decide.
 *
 * [DEC-V1-038] The candidate gives the final yes. A parent's yes says "we like
 * this match" and turns the same popup into a question for the candidate; a
 * request the family sent asks its own candidate too. "Decide later" hides it
 * for this sitting only — a request never lapses silently (FR043).
 *
 * What the card shows is what that reader may see before a connection: the
 * pre-connection-safe snippet (age, city, education, work, main photo) and who
 * sent it. "View profile" opens the profile in the reader's own lens — the
 * biodata for a parent, the candidate view for the candidate. */

const DISMISSED_KEY = "mangaly.requestPrompt.dismissed";

function dismissedIds(): Set<string> {
  try {
    return new Set(JSON.parse(sessionStorage.getItem(DISMISSED_KEY) ?? "[]") as string[]);
  } catch {
    return new Set();
  }
}

function dismiss(id: string) {
  try {
    const next = dismissedIds();
    next.add(id);
    sessionStorage.setItem(DISMISSED_KEY, JSON.stringify([...next]));
  } catch {
    /* private mode: the prompt simply returns next time */
  }
}

async function collect(session: Session): Promise<Decision[]> {
  const contexts = session.circles.length > 0 ? await getContexts() : null;
  const hidden = dismissedIds();
  return (await listDecisions(contexts, !!session.own_profile)).filter((d) => !hidden.has(d.request.id));
}

export default function RequestPrompt() {
  const { t } = useTranslation(["common", "circle", "profile"]);
  const pathname = usePathname();
  const [queue, setQueue] = useState<Decision[]>([]);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    getSession()
      .then((s) => (s ? collect(s) : []))
      .then((q) => alive && setQueue(q))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [pathname]);

  const current = queue[0];
  if (!current && !done) return null;

  if (done) {
    return (
      <div className="reqpop reqpop--done" role="status">
        <p>{done}</p>
        <button type="button" className="btn btn--ghost" onClick={() => setDone(null)}>
          {t("common:action.close", { defaultValue: "Close" })}
        </button>
      </div>
    );
  }

  const r = current.request;
  const person = current.person;
  const candidate = current.forName?.split(" ")[0];
  const who =
    (current.confirm ? null : r.subject_name) ?? person?.open_name ?? t("common:requestPrompt.someone");
  const facts = [
    person?.age ? t("profile:hub.ageYears", { age: person.age }) : null,
    person?.locality,
  ]
    .filter(Boolean)
    .join(" · ");
  const work = [
    person?.education_level
      ? t(`profile:option.highest_education_level.${person.education_level}`)
      : null,
    person?.profession,
  ]
    .filter(Boolean)
    .join(" · ");
  const relationText = (by: { relationship: string; relation?: string | null } | null | undefined) =>
    t(relationKey(by?.relation, by?.relationship ?? "relative")).toLowerCase();
  const sentBy = r.sent_by && !current.confirm
    ? t("common:requestPrompt.sentBy", {
        name: r.sent_by.display_name ?? "",
        relation: relationText(r.sent_by),
      })
    : null;
  // The question itself: asked in the family's name when the family acted first.
  const title = current.confirm
    ? t("common:decide.familySent", { relation: relationText(r.sent_by) })
    : !candidate && r.family_liked
      ? t("common:decide.familyLikes", { relation: relationText(r.family_answer) })
      : t("common:requestPrompt.title", { name: who });

  async function answer(yes: boolean) {
    setBusy(true);
    setError(null);
    const outcome = yes
      ? await accept(r.id, current.forCandidate)
      : current.confirm
        ? await withdraw(r.id)
        : await decline(r.id, current.forCandidate);
    setBusy(false);
    if (!outcome.ok) {
      setError(outcome.message ?? t("profile:view.link.failed"));
      return;
    }
    announceDecided(r.id);
    setQueue((q) => q.slice(1));
    if (yes) {
      setDone(
        outcome.data?.connected
          ? t("common:decide.matched")
          : candidate
            ? t("common:decide.familyLiked", { name: candidate })
            : t("common:decide.selfYes"),
      );
    }
  }

  return (
    <div className="reqpop" role="dialog" aria-modal="false" aria-labelledby="reqpop-title">
      <span className="reqpop__eyebrow">
        {current.forName
          ? t("common:requestPrompt.forCandidate", {
              name: current.forName.split(" ")[0],
              relation: t(current.asRelationKey ?? "circle:invite.relationshipOption.parent"),
            })
          : t("common:requestPrompt.forYou")}
      </span>
      <div className="reqpop__card">
        <Avatar photoUrl={person?.photo_url} name={r.subject_name ?? undefined} size={64} />
        <div className="reqpop__text">
          <h2 id="reqpop-title" className="reqpop__title">
            {title}
          </h2>
          {title !== t("common:requestPrompt.title", { name: who }) && person?.open_name && (
            <span className="reqpop__facts">{person.open_name}</span>
          )}
          {facts && <span className="reqpop__facts">{facts}</span>}
          {work && <span className="caption">{work}</span>}
          {sentBy && <span className="caption">{sentBy}</span>}
        </div>
      </div>
      <p className="caption reqpop__note">
        {current.confirm && r.target_yes
          ? t("common:decide.theySaidYes")
          : candidate
            ? t("common:decide.noteFamily", { name: candidate })
            : t("common:decide.noteSelf")}
      </p>
      {error && (
        <p className="form-error reqpop__note" role="alert">
          {error}
        </p>
      )}
      <div className="reqpop__actions">
        <Link
          className="btn btn--ghost"
          href={`/profile/${current.personId}`}
          onClick={() => {
            openSearchOf(current);
            dismiss(r.id);
            setQueue((q) => q.slice(1));
          }}
        >
          {t("common:requestPrompt.view")}
        </Link>
        <button
          type="button"
          className="btn btn--ghost"
          disabled={busy}
          onClick={() => {
            dismiss(r.id);
            setQueue((q) => q.slice(1));
          }}
        >
          {t("common:decide.later")}
        </button>
        <button type="button" className="btn btn--ghost" disabled={busy} onClick={() => void answer(false)}>
          {t(candidate ? "common:decide.familyNo" : "common:decide.no")}
        </button>
        <button type="button" className="btn btn--primary" disabled={busy} onClick={() => void answer(true)}>
          {t(candidate ? "common:decide.familyYes" : "common:decide.yes")}
        </button>
      </div>
      {queue.length > 1 && (
        <span className="caption reqpop__more">
          {t("common:requestPrompt.more", { count: queue.length - 1 })}
        </span>
      )}
    </div>
  );
}
