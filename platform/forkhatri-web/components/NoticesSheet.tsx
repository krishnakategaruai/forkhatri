"use client";

/**
 * The bell's content: Samaj notices sent to this member's Samaj by other Samajs
 * (docs/ParentApp/SAMAJ-NOTICES.md). Each reads "From Hyderabad Samaj · sent by …".
 * Opening one marks it read. A Samaj head can pass it on to their own members, who are
 * not office bearers and so are not in the app's list: the share sheet (WhatsApp on a
 * phone) opens with the notice text, and the share is recorded for the sender to see.
 * When nobody has sent anything, the honest empty state stays.
 */
import { useEffect, useState } from "react";
import { identity, INTL_LOCALE, type Lang, type NoticeInbox, type NoticeItem } from "@/lib/api";
import type { Translate } from "@/lib/i18n";
import { CheckIcon } from "./ui";

export function samajLabel(t: Translate, name: string | null | undefined): string {
  if (!name) return t("noticeCentral");
  return /samaj|समाज|సమాజ|ಸಮಾಜ/i.test(name) ? name : t("samajName", { name });
}

function when(iso: string, lang: Lang): string {
  return new Intl.DateTimeFormat(INTL_LOCALE[lang], { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }).format(new Date(iso));
}

export default function NoticesSheet({ t, lang, onUnread }: { t: Translate; lang: Lang; onUnread: (n: number) => void }) {
  const [inbox, setInbox] = useState<NoticeInbox | null>(null);
  const [failed, setFailed] = useState(false);
  const [openId, setOpenId] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    identity.notices().then(
      (data) => {
        if (!live) return;
        setInbox(data);
        onUnread(data.unread);
      },
      () => live && setFailed(true),
    );
    return () => {
      live = false;
    };
  }, [onUnread]);

  const update = (id: string, patch: Partial<NoticeItem>) => {
    if (!inbox) return;
    const items = inbox.items.map((i) => (i.id === id ? { ...i, ...patch } : i));
    const unread = items.filter((i) => !i.read_at).length;
    setInbox({ ...inbox, items, unread });
    onUnread(unread);
  };

  const open = (item: NoticeItem) => {
    setOpenId(item.id);
    if (!item.read_at) {
      update(item.id, { read_at: new Date().toISOString() });
      void identity.readNotice(item.id).catch(() => undefined);
    }
  };

  const share = async (item: NoticeItem) => {
    const heading = t("noticeShareHeading", { samaj: samajLabel(t, item.from_samaj) });
    const text = [heading, "", item.title, item.body, item.link ?? ""].filter((line, i) => i < 2 || line).join("\n");
    try {
      if (typeof navigator.share === "function") await navigator.share({ text });
      else window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank", "noopener,noreferrer");
    } catch {
      return; // the member closed the share sheet: nothing was shared
    }
    update(item.id, { shared_at: new Date().toISOString() });
    void identity.shareNotice(item.id).catch(() => undefined);
  };

  if (!inbox || inbox.items.length === 0) {
    return (
      <div className="empty-state" aria-busy={!inbox && !failed}>
        <span className="empty-orb" aria-hidden="true">
          <CheckIcon size={26} />
        </span>
        <p className="empty-title">{t("notificationsEmptyTitle")}</p>
        <p className="empty-body">{t("notificationsEmptyBody")}</p>
      </div>
    );
  }

  const current = inbox.items.find((i) => i.id === openId);
  if (current) {
    return (
      <article className="notice-open">
        <button type="button" className="notice-back" onClick={() => setOpenId(null)}>
          ← {t("noticeBackToList")}
        </button>
        <p className="notice-from">{t("noticeFrom", { samaj: samajLabel(t, current.from_samaj), name: current.sender_name })}</p>
        <h3 className="notice-title">{current.title}</h3>
        <p className="notice-when">{when(current.sent_at, lang)}</p>
        <p className="notice-body">{current.body}</p>
        {current.link && (
          <a className="notice-link" href={current.link} target="_blank" rel="noopener noreferrer">
            {t("noticeOpenLink")}
          </a>
        )}
        {inbox.can_share &&
          (current.shared_at ? (
            <p className="notice-shared">{t("noticeShared")}</p>
          ) : (
            <button type="button" className="notice-share" onClick={() => void share(current)}>
              {t("noticeShare")}
            </button>
          ))}
      </article>
    );
  }

  return (
    <section aria-label={t("noticesHeading")}>
      <div className="notice-head">
        <h3>{t("noticesHeading")}</h3>
        {inbox.unread > 0 && <span className="notice-new">{t("noticesNew", { n: inbox.unread })}</span>}
      </div>
      <ul className="notice-list">
        {inbox.items.map((item) => (
          <li key={item.id}>
            <button type="button" className="notice-row" data-unread={item.read_at ? undefined : ""} onClick={() => open(item)}>
              <span className="notice-row-from">{samajLabel(t, item.from_samaj)}</span>
              <span className="notice-row-title">{item.title}</span>
              <span className="notice-row-when">{when(item.sent_at, lang)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
