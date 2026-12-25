"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { Avatar } from "@/components/Avatar";
import { getSession, type Session } from "@/lib/auth";
import { getMemberProfile } from "@/lib/profile";
import {
  contextKey,
  firstName,
  pickContext,
  readStoredContext,
  switchContext,
  type ActiveContext,
} from "@/lib/activeContext";
import { getContexts, relationKey, type CircleContext, type Contexts } from "@/lib/homeCircle";
import { entranceUrl, signOutOfForKhatri } from "@/lib/platform";

/* Who is signed in, always visible: the right-most item of every top-level
 * header (the owner's standing rule — profile last, top right). The owner
 * could not tell which person a tab was signed in as; a matrimony app where
 * a parent and a candidate may share a phone needs that answer on every
 * screen, not buried in a settings page.
 *
 * The menu names the person and every search they are in — their own and each
 * one they help with — saying who they are to that person and what they may do
 * (roles are per relation, never per account). Tapping a search opens it. Then
 * the account actions. */

function capabilityKey(c: CircleContext): string {
  if (c.can_answer) return "circle:members.can.parent";
  if (c.can_send) return "circle:members.can.send";
  return c.acting_status === "requested"
    ? "circle:members.can.requested"
    : "circle:members.can.suggest";
}

export default function AccountButton() {
  const router = useRouter();
  // What this person may do in each search; read when the menu is opened.
  const [contexts, setContexts] = useState<Contexts | null>(null);
  const { t, i18n } = useTranslation(["common", "circle", "profile"]);
  const [session, setSession] = useState<Session | null>(null);
  const [open, setOpen] = useState(false);
  const [memberPhoto, setMemberPhoto] = useState<string | null>(null);
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let alive = true;
    getSession()
      .then(async (s) => {
        if (!alive) return;
        setSession(s);
        // [DEC-V1-027] Someone who is not a candidate shows their member photo.
        if (s && !s.own_profile) {
          const m = await getMemberProfile().catch(() => null);
          if (alive) setMemberPhoto(m?.photo_url ?? null);
        }
      })
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, []);

  // Close on outside click or Escape.
  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (root.current && !root.current.contains(e.target as Node))
        setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  if (!session)
    return <span className="account__placeholder" aria-hidden="true" />;

  const name = session.display_name || session.own_profile?.name || "";
  const photo = session.own_profile?.primary_photo_url ?? memberPhoto;

  const active = open && contexts ? pickContext(contexts, readStoredContext()) : null;
  const activeKey = active ? contextKey(active) : null;

  function searchRow(row: {
    key: string;
    title: string;
    relation?: string;
    can?: string;
    next: ActiveContext | null;
  }) {
    const isOpen = row.key === activeKey;
    return (
      <button
        key={row.key}
        type="button"
        role="menuitemradio"
        aria-checked={isOpen}
        className={`account__search${isOpen ? " is-open" : ""}`}
        disabled={!row.next}
        onClick={() => {
          if (!row.next) return;
          switchContext(row.next);
          setOpen(false);
          router.push("/");
        }}
      >
        <span className="account__search-title">
          {row.title}
          {isOpen && <span className="account__search-now">{t("common:account.current")}</span>}
        </span>
        {row.relation && <span>{row.relation}</span>}
        {row.can && <span className="caption">{row.can}</span>}
      </button>
    );
  }

  return (
    <div className="account" ref={root}>
      <button
        type="button"
        className="account__button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={t("common:account.menu", { name })}
        title={name}
        onClick={() => {
          if (!open) void getContexts().then(setContexts);
          setOpen(!open);
        }}
      >
        <Avatar name={name} photoUrl={photo} size={34} />
        {/* First name under the picture, small — whose screen this is, at a glance. */}
        <span className="account__caption">{name.split(" ")[0]}</span>
      </button>

      {open && (
        <div className="account__menu" role="menu">
          <div className="account__who">
            <Avatar name={name} photoUrl={photo} size={48} />
            <span className="account__who-text">
              <span className="account__name">{name}</span>
              <span className="caption">{t("common:account.signedIn")}</span>
            </span>
          </div>

          <div className="account__roles">
            <span className="account__label">{t("common:account.searches")}</span>
            {session.own_profile &&
              searchRow({
                key: "self",
                title: t("common:account.mine"),
                can: t("common:account.selfCan"),
                next: contexts?.own_profile ? { kind: "self" } : null,
              })}
            {session.circles.map((c) => {
              const circle = contexts?.circles.find(
                (x) => x.candidate_account_id === c.candidate_account_id,
              );
              return searchRow({
                key: c.candidate_account_id,
                title: c.candidate_name,
                relation: t("circle:roleLine.youAre", {
                  name: firstName(c.candidate_name),
                  relation: t(relationKey(c.relation, c.relationship)).toLocaleLowerCase(i18n.language),
                }),
                can: circle ? t(capabilityKey(circle)) : undefined,
                next: circle ? { kind: "family", circle } : null,
              });
            })}
            {!session.own_profile && session.circles.length === 0 && (
              <span className="account__role account__role--muted">
                {t("common:account.noRole")}
              </span>
            )}
          </div>

          <nav className="account__links">
            <Link href="/me" role="menuitem" onClick={() => setOpen(false)}>
              {t("common:account.myProfile")}
            </Link>
            {session.managed_profiles.map((m) => (
              <Link
                key={m.account_id}
                href={`/me?manage=${m.account_id}`}
                role="menuitem"
                onClick={() => setOpen(false)}
              >
                {t("common:account.fillIn", { name: m.name.split(" ")[0] })}
              </Link>
            ))}
            <Link href="/circle" role="menuitem" onClick={() => setOpen(false)}>
              {t("common:account.homeCircle")}
            </Link>
            {/* One way in for every new search: your own, one you make for
                someone, or one you ask to join. */}
            <Link
              href="/profile/create?start=1"
              role="menuitem"
              onClick={() => setOpen(false)}
            >
              {t("common:account.start")}
            </Link>
            {/* [DEC-V1-030] The way back to ForKhatri lives here on a phone
                (and in the sidebar on a desktop) instead of taking a slot in
                every page's header. A plain <a>: the hub is another zone.
                Once, at the end of the menu, just above sign-out. */}
            <a href={entranceUrl()} role="menuitem">
              {t("common:platform.backToHub")}
            </a>
            <button
              type="button"
              role="menuitem"
              className="account__signout"
              onClick={() => void signOutOfForKhatri()}
            >
              {t("common:account.signOut")}
            </button>
          </nav>
        </div>
      )}
    </div>
  );
}
