"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { relationKey, type CircleContext } from "@/lib/homeCircle";
import { listContacts, openDirect, openFamilyConversation, threadHref, type Contact } from "@/lib/messages";
import type { HandledByInfo } from "@/lib/profile";

/* [DEC-V1-038] After a match, a parent or relative talks to the other family from
   the profile itself. First whoever made that profile, else a parent or guardian,
   else the candidate; the group of both families comes second. Nothing here
   exists before the match: the server lists no one until then. */
export default function FamilyChatButtons({
  accountId,
  connectionId,
  circle,
  handledBy,
}: {
  accountId: string;
  connectionId: string;
  circle: CircleContext;
  handledBy?: HandledByInfo | null;
}) {
  const { t } = useTranslation(["common", "circle"]);
  const router = useRouter();
  const [people, setPeople] = useState<Contact[]>([]);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let alive = true;
    listContacts()
      .then((all) => {
        if (alive) setPeople(all.filter((c) => !c.mine && c.side_account_id === accountId));
      })
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [accountId]);

  const elder = (c: Contact) => c.role === "parent" || c.role === "guardian";
  const them = people.find((c) => c.account_id === accountId);
  const first =
    people.find((c) => c !== them && !!handledBy?.relation && c.relation === handledBy.relation) ??
    people.find(elder) ??
    them;
  // Only a parent or guardian starts the group; a relative finds it in Messages.
  const mayGroup = circle.relationship_type === "parent" || circle.relationship_type === "guardian";
  if (!first && !mayGroup) return null;

  async function write(to: Contact) {
    setBusy(true);
    setFailed(false);
    const outcome = await openDirect(to.account_id);
    setBusy(false);
    if (outcome.ok) router.push(threadHref(outcome.data.conversation_id, "direct"));
    else setFailed(true);
  }

  async function group() {
    setBusy(true);
    setFailed(false);
    const outcome = await openFamilyConversation(connectionId);
    setBusy(false);
    if (outcome.ok) router.push(threadHref(connectionId, "family"));
    else setFailed(true);
  }

  return (
    <section className="card famchat" aria-labelledby="famchat-title">
      <h2 className="h2" id="famchat-title">
        {t("common:familyChat.title")}
      </h2>
      {first && (
        <button type="button" className="btn btn--primary" disabled={busy} onClick={() => void write(first)}>
          {first === them
            ? t("common:familyChat.candidate", { name: (first.display_name ?? "").split(" ")[0] })
            : t("common:familyChat.person", {
                name: first.display_name ?? "",
                relation: t(relationKey(first.relation, first.role)).toLowerCase(),
              })}
        </button>
      )}
      {mayGroup && (
        <button type="button" className="btn btn--ghost" disabled={busy} onClick={() => void group()}>
          {t("common:familyChat.group")}
        </button>
      )}
      <p className="caption">
        {t("common:familyChat.as", {
          candidate: circle.candidate_name.split(" ")[0],
          relation: t(relationKey(circle.relation, circle.relationship_type)).toLowerCase(),
        })}
      </p>
      {failed && (
        <p className="form-error" role="alert">
          {t("common:familyChat.failed")}
        </p>
      )}
    </section>
  );
}
