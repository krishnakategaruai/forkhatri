"use client";

/* Says where the person stands with a form, all the time: not saved yet, saving,
   saved and what comes next, or why it was not saved. The button never just goes
   grey: when something is missing, pressing it says what. */

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Check, CircleAlert, PencilLine } from "lucide-react";
import { errorText } from "@/lib/errors";

type Phase = "idle" | "saving" | "saved" | "failed";

/** Compares a form with its last saved version, and guards the way out while they differ. */
export function useSaving<T>(value: T, baseline: T | null, save: () => Promise<unknown>, missing: string | null = null) {
  const { t } = useTranslation();
  const [phase, setPhase] = useState<Phase>("idle");
  const [problem, setProblem] = useState<{ text: string; at: string } | null>(null);
  const now = JSON.stringify(value);
  const dirty = baseline === null || now !== JSON.stringify(baseline);
  const guard = baseline !== null && dirty;

  useEffect(() => {
    if (!guard) return;
    const ask = t("save.leave");
    const unload = (e: BeforeUnloadEvent) => e.preventDefault();
    // The tabs are ordinary links, so the browser's own warning never sees them.
    const click = (e: MouseEvent) => {
      const a = (e.target as Element | null)?.closest?.("a[href]") as HTMLAnchorElement | null;
      if (!a || a.target === "_blank" || e.metaKey || e.ctrlKey || a.getAttribute("href")?.startsWith("#")) return;
      if (!window.confirm(ask)) { e.preventDefault(); e.stopPropagation(); }
    };
    window.addEventListener("beforeunload", unload);
    document.addEventListener("click", click, true);
    return () => { window.removeEventListener("beforeunload", unload); document.removeEventListener("click", click, true); };
  }, [guard, t]);

  const run = useCallback(async (): Promise<boolean> => {
    if (missing) { setProblem({ text: missing, at: now }); setPhase("failed");
      // Take the person to the field, which may be far up the page.
      requestAnimationFrame(() => { const f = document.querySelector<HTMLElement>('[aria-invalid="true"], .area-add[data-bad="true"]'); f?.scrollIntoView({ block: "center", behavior: "smooth" }); f?.focus({ preventScroll: true }); });
      return false;
    }
    setPhase("saving"); setProblem(null);
    try { await save(); setPhase("saved"); return true; }
    catch (e) { setProblem({ text: errorText(t, e), at: now }); setPhase("failed"); return false; }
  }, [missing, now, save, t]);

  // Editing anything takes the old answer away.
  return { dirty, phase, problem: phase === "failed" && problem?.at === now ? problem.text : null, run };
}

export function SaveBar({ state, isNew = false, next, children }: {
  state: ReturnType<typeof useSaving>; isNew?: boolean; next?: React.ReactNode; children?: React.ReactNode;
}) {
  const { t } = useTranslation();
  const { dirty, phase, problem, run } = state;
  const busy = phase === "saving";
  const clean = !dirty && !busy && !problem;
  const tone = problem ? "bad" : busy ? "busy" : clean ? "ok" : "edit";
  return (
    <div className="save-bar" data-tone={tone}>
      <div className="save-state" role={problem ? "alert" : "status"}>
        {problem ? <CircleAlert size={18} aria-hidden /> : clean ? <span className="save-tick" key={phase} aria-hidden><Check size={14} strokeWidth={3} /></span> : <PencilLine size={17} aria-hidden />}
        <span>
          {problem ? <><b>{t("save.failed")}</b> {problem}</>
            : busy ? t("save.saving")
            : clean ? <><b>{t(phase === "saved" ? "save.done" : "save.all")}</b> {next}</>
            : t(isNew ? "save.new" : "save.dirty")}
        </span>
      </div>
      {children}
      {!clean && <button type="button" className="btn btn-primary btn-lg" aria-busy={busy} onClick={() => { if (!busy) void run(); }}>{busy ? t("save.saving") : t("common.save")}</button>}
    </div>
  );
}
