"use client";

/**
 * Samaj Notices: notices BETWEEN Samajs (docs/ParentApp/SAMAJ-NOTICES.md).
 *
 * An office bearer of a Samaj (a chapter) sends on behalf of that Samaj to the office
 * bearers of the other Samajs; national office sends on behalf of the central committee.
 * The screen is one column: what your Samaj has sent (read counts first, the reason
 * people come back), and a composer that opens in place. The composer shows, before
 * sending, exactly who it reaches (a live count) and a preview of how it will read:
 * "From Hyderabad Samaj · sent by Ravi Kumar Khatri".
 * Never shows a phone number or email: names and Samajs only.
 */
import { useEffect, useMemo, useState } from "react";
import { admin, type NoticeCompose, type NoticeDetail, type NoticeSamaj } from "@/lib/admin-api";
import type { AdminT } from "@/lib/admin-i18n";
import { Badge, Chips, Dialog, Empty, errorMessage, ErrorLine, Field, formatDateTime, Loading, PageHead, Section, useConsole, useLoad } from "./kit";

const CENTRAL = "central";

/** "Hyderabad" → "Hyderabad Samaj" (unless the name already says Samaj); null → central committee. */
export function samajLabel(t: AdminT, name: string | null | undefined): string {
  if (!name) return t("noticeCentral");
  return /samaj|समाज|సమాజ|ಸಮಾಜ/i.test(name) ? name : t("samajName", { name });
}

export default function Notices() {
  const { t, lang, version, changed } = useConsole();
  const sent = useLoad(() => admin.notices(), [version]);
  const compose = useLoad(() => admin.noticeCompose(), [version]);
  const [composing, setComposing] = useState(false);
  const [openId, setOpenId] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const error = sent.error ? errorMessage(t, sent.error) : null;
  const canSend = (compose.data?.send_as.length ?? 0) > 0;

  return (
    <div className="adm-page">
      <PageHead
        title={t("noticesTitle")}
        sub={t("noticesSub")}
        actions={
          canSend &&
          !composing && (
            <button type="button" className="adm-btn primary" onClick={() => setComposing(true)}>
              {t("newNotice")}
            </button>
          )
        }
      />
      {notice && (
        <p className="adm-success" role="status">
          {notice}
        </p>
      )}
      <ErrorLine error={error} />

      {composing && compose.data && (
        <Composer
          data={compose.data}
          onCancel={() => setComposing(false)}
          onSent={(n) => {
            setComposing(false);
            setNotice(t("noticeSentOk", { n }));
            changed();
          }}
        />
      )}

      <Section title={t("noticeSentList")}>
        {!sent.data ? (
          <Loading />
        ) : sent.data.length === 0 ? (
          <Empty>{t("noticeNoneSent")}</Empty>
        ) : (
          <ul className="adm-list adm-card">
            {sent.data.map((n) => (
              <li key={n.id}>
                <button type="button" className="adm-row adm-notice-row" onClick={() => setOpenId(n.id)}>
                  <span className="adm-row-main">
                    <span className="adm-row-title">{n.title}</span>
                    <span className="adm-row-sub">
                      {t("noticeFromLine", { samaj: samajLabel(t, n.from_samaj), name: n.sender_name })} · {formatDateTime(n.sent_at, lang)}
                    </span>
                  </span>
                  <span className="adm-notice-count">
                    <Badge tone={n.read === n.recipients ? "ok" : "neutral"}>{t("noticeReadCount", { read: n.read, total: n.recipients })}</Badge>
                    {n.shared > 0 && <span className="adm-muted">{t("noticeSharedCount", { n: n.shared })}</span>}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Dialog open={openId !== null} onClose={() => setOpenId(null)} title={t("noticesTitle")}>
        {openId && <Detail id={openId} onChanged={changed} />}
      </Dialog>
    </div>
  );
}

function Composer({ data, onCancel, onSent }: { data: NoticeCompose; onCancel: () => void; onSent: (n: number) => void }) {
  const { t, me } = useConsole();
  const [asSamaj, setAsSamaj] = useState(data.send_as[0]?.key ?? "");
  const [scope, setScope] = useState<"all" | "choose">("all");
  const [chosen, setChosen] = useState<string[]>([]);
  const [who, setWho] = useState<"all" | "heads">("all");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [link, setLink] = useState("");
  const [reach, setReach] = useState<{ people: number; samajs: number } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const sender = data.send_as.find((o) => o.key === asSamaj);
  const left = Math.max(0, data.daily_limit - (sender?.sent_today ?? 0));
  const others = useMemo(() => data.samajs.filter((s) => s.key !== asSamaj && s.office_bearers > 0), [data.samajs, asSamaj]);
  const audience = useMemo(
    () => ({
      as_samaj: asSamaj,
      chapters: scope === "choose" ? chosen.filter((k) => k !== asSamaj) : [],
      roles: who === "heads" ? ["chapter_head"] : [],
    }),
    [asSamaj, scope, chosen, who],
  );

  // Live reach, a beat after the last change.
  useEffect(() => {
    if (!asSamaj) return;
    let live = true;
    const id = window.setTimeout(() => {
      if (scope === "choose" && audience.chapters.length === 0) {
        if (live) setReach({ people: 0, samajs: 0 });
        return;
      }
      admin.noticeAudience(audience).then(
        (r) => live && setReach(r),
        () => live && setReach(null),
      );
    }, 250);
    return () => {
      live = false;
      window.clearTimeout(id);
    };
  }, [asSamaj, audience, scope]);

  const linkOk = !link.trim() || /^https:\/\//.test(link.trim());
  const ready = title.trim().length >= 3 && body.trim().length >= 3 && linkOk && (reach?.people ?? 0) > 0 && left > 0 && !busy;

  const send = async () => {
    setBusy(true);
    setError(null);
    try {
      const result = await admin.sendNotice({ ...audience, title: title.trim(), body: body.trim(), link: link.trim() || null });
      onSent(result.recipients);
    } catch (e) {
      setError(errorMessage(t, e));
      setBusy(false);
    }
  };

  const toggle = (key: string) => setChosen((list) => (list.includes(key) ? list.filter((k) => k !== key) : [...list, key]));

  return (
    <section className="adm-card adm-compose" aria-label={t("newNotice")}>
      {data.send_as.length > 1 ? (
        <Field label={t("noticeSendAs")}>
          <select className="adm-input" value={asSamaj} onChange={(e) => setAsSamaj(e.target.value)}>
            {data.send_as.map((o) => (
              <option key={o.key} value={o.key}>
                {o.key === CENTRAL ? t("noticeCentral") : samajLabel(t, o.name)}
              </option>
            ))}
          </select>
        </Field>
      ) : (
        <p className="adm-muted">
          {t("noticeSendAs")}: <strong>{asSamaj === CENTRAL ? t("noticeCentral") : samajLabel(t, sender?.name)}</strong>
        </p>
      )}

      <div className="adm-field">
        <span className="adm-field-label">{t("noticeTo")}</span>
        <Chips
          label={t("noticeTo")}
          value={scope}
          onChange={setScope}
          options={[
            { value: "all", label: t("noticeAllSamajs") },
            { value: "choose", label: t("noticeChooseSamajs") },
          ]}
        />
        {scope === "choose" && <SamajPicker samajs={others} chosen={chosen} onToggle={toggle} />}
      </div>

      <div className="adm-field">
        <span className="adm-field-label">{t("noticeWho")}</span>
        <Chips
          label={t("noticeWho")}
          value={who}
          onChange={setWho}
          options={[
            { value: "all", label: t("noticeAllBearers") },
            { value: "heads", label: t("noticeHeadsOnly") },
          ]}
        />
      </div>

      <p className="adm-notice-reach" aria-live="polite">
        {reach === null ? "…" : reach.people > 0 ? t("noticeReach", { people: reach.people, samajs: reach.samajs }) : t("noticeReachNone")}
      </p>

      <Field label={t("noticeTitleLabel")}>
        <input className="adm-input" value={title} maxLength={120} onChange={(e) => setTitle(e.target.value)} />
      </Field>
      <Field label={t("noticeBodyLabel")}>
        <textarea className="adm-input" rows={5} value={body} maxLength={2000} onChange={(e) => setBody(e.target.value)} />
      </Field>
      <Field label={t("noticeLinkLabel")} hint={t("noticeLinkHint")}>
        <input className="adm-input" type="url" inputMode="url" value={link} maxLength={300} onChange={(e) => setLink(e.target.value)} placeholder="https://" />
      </Field>

      <div className="adm-field">
        <span className="adm-field-label">{t("noticePreview")}</span>
        <article className="adm-notice-preview">
          <p className="adm-notice-from">
            {t("noticeFromLine", { samaj: asSamaj === CENTRAL ? t("noticeCentral") : samajLabel(t, sender?.name), name: me.member.display_name ?? "" })}
          </p>
          <h3>{title.trim() || t("noticeTitleLabel")}</h3>
          {body.trim() && <p className="adm-notice-body">{body.trim()}</p>}
          {link.trim() && linkOk && <p className="adm-notice-link">{link.trim()}</p>}
        </article>
      </div>

      <p className="adm-muted">{t("noticeLeftToday", { n: left, max: data.daily_limit })}</p>
      <ErrorLine error={error} />
      <div className="adm-actions">
        <button type="button" className="adm-btn" onClick={onCancel} disabled={busy}>
          {t("noticeBack")}
        </button>
        <button type="button" className="adm-btn primary" onClick={() => void send()} disabled={!ready}>
          {busy ? t("noticeSending") : t("noticeSend")}
        </button>
      </div>
    </section>
  );
}

function SamajPicker({ samajs, chosen, onToggle }: { samajs: NoticeSamaj[]; chosen: string[]; onToggle: (key: string) => void }) {
  const { t } = useConsole();
  return (
    <ul className="adm-notice-samajs">
      {samajs.map((s) => (
        <li key={s.key}>
          <label className="adm-check">
            <input type="checkbox" checked={chosen.includes(s.key)} onChange={() => onToggle(s.key)} />
            <span>{samajLabel(t, s.name)}</span>
            <span className="adm-muted">{s.office_bearers}</span>
          </label>
        </li>
      ))}
    </ul>
  );
}

function Detail({ id, onChanged }: { id: string; onChanged: () => void }) {
  const { t, lang } = useConsole();
  const detail = useLoad(() => admin.notice(id), [id]);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const d: NoticeDetail | null = detail.data;
  if (detail.error) return <ErrorLine error={errorMessage(t, detail.error)} />;
  if (!d) return <Loading />;
  const unread = d.recipients.filter((r) => !r.read_at);
  const outboundOff = d.recipients.some((r) => r.outbound === "not_configured");

  const remind = async () => {
    setBusy(true);
    setError(null);
    try {
      const r = await admin.remindNotice(id);
      setMessage(t("noticeReminded", { n: r.reminded }));
      detail.reload();
      onChanged();
    } catch (e) {
      setError(errorMessage(t, e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="adm-stack">
      <article className="adm-notice-preview">
        <p className="adm-notice-from">{t("noticeFromLine", { samaj: samajLabel(t, d.from_samaj), name: d.sender_name })}</p>
        <h3>{d.title}</h3>
        <p className="adm-notice-body">{d.body}</p>
        {d.link && (
          <a className="adm-plain-link" href={d.link} target="_blank" rel="noopener noreferrer">
            {d.link}
          </a>
        )}
        <p className="adm-muted">{formatDateTime(d.sent_at, lang)}</p>
      </article>
      <p>
        <Badge tone={d.read === d.recipients.length ? "ok" : "neutral"}>{t("noticeReadCount", { read: d.read, total: d.recipients.length })}</Badge>
      </p>
      {outboundOff && <p className="adm-muted">{t("noticeOutboundOff")}</p>}
      {message && (
        <p className="adm-success" role="status">
          {message}
        </p>
      )}
      <ErrorLine error={error} />
      {unread.length > 0 && (
        <button type="button" className="adm-btn" onClick={() => void remind()} disabled={busy}>
          {t("noticeRemind")}
        </button>
      )}
      <ul className="adm-list">
        {d.recipients.map((r) => (
          <li key={r.member_id} className="adm-row">
            <span className="adm-row-main">
              <span className="adm-row-title">{r.name}</span>
              {r.samaj && <span className="adm-row-sub">{samajLabel(t, r.samaj)}</span>}
            </span>
            {r.read_at ? <Badge tone="ok">{t("noticeReadBy")}</Badge> : <Badge>{t("noticeNotRead")}</Badge>}
          </li>
        ))}
      </ul>
    </div>
  );
}
