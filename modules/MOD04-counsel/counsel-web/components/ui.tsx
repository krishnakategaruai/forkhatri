"use client";

import { ViewTransition, createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Star, ShieldCheck } from "lucide-react";
import { initials } from "@/lib/format";
import { mediaUrl } from "@/lib/api";
import { Scene } from "@/components/motion";
import { errorCode, errorText } from "@/lib/errors";

/* ---------- Toast ---------- */
const ToastCtx = createContext<(msg: string) => void>(() => {});
export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [msg, setMsg] = useState<string | null>(null);
  const timer = useRef<number | null>(null);
  const show = useCallback((m: string) => {
    setMsg(m);
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setMsg(null), 2800);
  }, []);
  return (
    <ToastCtx.Provider value={show}>
      {children}
      {msg && <div key={msg} className="toast" role="status"><i className="toast-dot" aria-hidden />{msg}</div>}
    </ToastCtx.Provider>
  );
}
export const useToast = () => useContext(ToastCtx);

/* ---------- Avatar ---------- */
/** A quiet tint per person, the same every time, so people without a photo are still easy to tell apart. */
const TONES = 5;
export function toneOf(name: string): number {
  let h = 0;
  for (const ch of name) h = (h * 31 + (ch.codePointAt(0) ?? 0)) >>> 0;
  return h % TONES;
}
export function Avatar({ name, url, size = 48 }: { name: string; url?: string | null; size?: number }) {
  return (
    <span className="avatar" data-tone={toneOf(name)} style={{ width: size, height: size, fontSize: size * 0.38 }} aria-hidden>
      {url ? <img loading="lazy" decoding="async" src={mediaUrl(url) ?? ""} alt="" /> : initials(name)}
    </span>
  );
}

/** A person's picture that travels: the same `person` on the next page picks up where this one was. */
export function MovingAvatar({ person, on = true, ...rest }: { person: string; on?: boolean; name: string; url?: string | null; size?: number }) {
  return <ViewTransition name={on ? `person-${person}` : undefined} share="person" default="none"><Avatar {...rest} /></ViewTransition>;
}

/* ---------- Stars ---------- */
export function Stars({ value, count }: { value: number | null; count?: number }) {
  const { t } = useTranslation();
  if (value === null || value === undefined) return <span className="tiny muted">{t("card.new")}</span>;
  return (
    <span className="row" style={{ gap: 6 }}>
      <span className="stars" aria-label={t("a11y.rating", { value })}>
        {[1, 2, 3, 4, 5].map((i) => (
          <Star key={i} fill={i <= Math.round(value) ? "currentColor" : "none"} strokeWidth={1.5} />
        ))}
      </span>
      <span className="small num">{value.toFixed(1)}</span>
      {count !== undefined && <span className="tiny muted">({count})</span>}
    </span>
  );
}

export function StarInput({ value, onChange, label }: { value: number; onChange: (v: number) => void; label: string }) {
  return (
    <div className="between">
      <span className="small">{label}</span>
      <span className="stars-input" role="radiogroup" aria-label={label}>
        {[1, 2, 3, 4, 5].map((i) => (
          <button key={i} type="button" className={i <= value ? "on" : ""} onClick={() => onChange(i)} role="radio" aria-checked={i === value} aria-label={String(i)}>
            <Star fill={i <= value ? "currentColor" : "none"} strokeWidth={1.5} />
          </button>
        ))}
      </span>
    </div>
  );
}

/* ---------- Verification tags ---------- */
export function VerifiedTags({ dims, max = 3 }: { dims: string[]; max?: number }) {
  const { t } = useTranslation();
  if (!dims.length) return null;
  const shown = dims.slice(0, max);
  return (
    <span className="row" style={{ gap: 6 }}>
      {shown.map((d) => (
        <span key={d} className="tag tag-verified"><ShieldCheck size={12} strokeWidth={2} />{t(`verify.${d}`)}</span>
      ))}
      {dims.length > max && <span className="tag">+{dims.length - max}</span>}
    </span>
  );
}

/** The same checks as one quiet line, for cards where a row of pills would shout over the person. */
export function VerifiedLine({ dims, max = 3 }: { dims: string[]; max?: number }) {
  const { t } = useTranslation();
  if (!dims.length) return null;
  return (
    <p className="vline">
      <ShieldCheck size={14} strokeWidth={2} aria-hidden />
      <span>{dims.slice(0, max).map((d) => t(`verify.${d}`)).join(", ")}{dims.length > max && ` +${dims.length - max}`}</span>
    </p>
  );
}

/* ---------- Empty ---------- */
export function Empty({ title, body, action, art }: { title: string; body?: string; action?: React.ReactNode; art?: "talk" | "search" | "calendar" }) {
  return (
    <div className="empty">
      <Scene kind={art} />
      <h3>{title}</h3>
      {body && <p className="small">{body}</p>}
      {action && <div style={{ marginTop: 16 }}>{action}</div>}
    </div>
  );
}

export function Skeleton({ h = 90, n = 3 }: { h?: number; n?: number }) {
  // Tall blocks stand in for person cards, so the page keeps its shape when the real ones arrive.
  const cards = h >= 150;
  return (
    <div className={cards ? "grid grid-2" : "stack"} aria-hidden>
      {Array.from({ length: n }).map((_, i) => cards ? (
        <div key={i} className="skel-card" style={{ minHeight: h }}><i className="skel dot-l" /><i className="skel" /><i className="skel" /><i className="skel" /></div>
      ) : <div key={i} className="skel" style={{ height: h }} />)}
    </div>
  );
}

/** What a page shows until its data arrives: a skeleton, or why it did not arrive and a way to try again. */
export function Pending({ error, onRetry, h, n }: { error: unknown; onRetry?: () => void; h?: number; n?: number }) {
  const { t } = useTranslation();
  if (!error) return <Skeleton h={h} n={n} />;
  const gone = ["not_found", "forbidden"].includes(errorCode(error) ?? "");
  return (
    <div role="alert">
      <Empty title={t(gone ? "load.gone_title" : "load.failed_title")} body={gone ? t("load.gone_body") : errorText(t, error)}
        action={!gone && onRetry ? <button className="btn btn-primary" onClick={onRetry}>{t("common.retry")}</button> : undefined} />
    </div>
  );
}

/** Runs an action and says how it ended: `done` when it worked, the reason when it did not. */
export function useAct() {
  const { t } = useTranslation();
  const toast = useToast();
  return useCallback(async (fn: () => Promise<unknown>, done?: string): Promise<boolean> => {
    try { await fn(); if (done) toast(done); return true; }
    catch (e) { toast(errorText(t, e)); return false; }
  }, [t, toast]);
}

/* ---------- Dialog ---------- */
export function Dialog({ open, onClose, children, title }: { open: boolean; onClose: () => void; children: React.ReactNode; title?: string }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog ref={ref} className="dialog" onClose={onClose} onClick={(e) => { if (e.target === ref.current) onClose(); }}>
      <div className="card-pad stack">
        {title && <h3>{title}</h3>}
        {children}
      </div>
    </dialog>
  );
}

/* ---------- Async data hook ---------- */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(true);
  // The latest loader is read through a ref; `deps` decide when to load again.
  const fnRef = useRef(fn);
  useEffect(() => { fnRef.current = fn; });
  const key = JSON.stringify(deps);
  const latest = useRef(0);
  // Reloading keeps what is on screen; only new `deps` start again from nothing.
  const run = useCallback(async () => {
    const mine = ++latest.current;
    setError(null);
    try { const d = await fnRef.current(); if (mine === latest.current) setData(d); }
    catch (e) { if (mine === latest.current) setError(e); }
    finally { if (mine === latest.current) setLoading(false); }
  }, []);
  useEffect(() => { setData(null); setLoading(true); void run(); }, [run, key]);
  return { data, error, loading, reload: run, setData };
}

/** The current time, refreshed every `ms` — keeps time checks out of render. */
export function useNow(ms = 30000): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const h = window.setInterval(() => setNow(Date.now()), ms); return () => window.clearInterval(h); }, [ms]);
  return now;
}

/* ---------- Booking status ---------- */
export function StatusTag({ status, role }: { status: string; role?: "seeker" | "provider" }) {
  const { t } = useTranslation();
  const cls = status === "confirmed" || status === "in_progress" ? "tag-ok" : status === "completed" ? "tag" : status.startsWith("cancel") || status.startsWith("no_show") ? "tag-danger" : "tag-warn";
  // Who cancelled or missed it reads differently for each side ("Cancelled by you" vs "Cancelled by the client").
  const label = role ? t(`status_for.${role}.${status}`, { defaultValue: t(`status.${status}`) }) : t(`status.${status}`);
  return <span className={`tag ${cls}`}>{label}</span>;
}
