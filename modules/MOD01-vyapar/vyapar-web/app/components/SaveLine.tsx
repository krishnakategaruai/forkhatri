"use client";

// Under a settings form: says where it stands. Save is there when there is
// something to save and gone when there is not, so nobody stares at a grey
// button wondering whether it worked. Leaving with changes asks first.
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Check } from "lucide-react";

export default function SaveLine({ dirty, saving, saved, onSave }: { dirty: boolean; saving: boolean; saved: boolean; onSave: () => void }) {
  const { t } = useTranslation("common");
  useEffect(() => {
    if (!dirty) return;
    const unload = (e: BeforeUnloadEvent) => e.preventDefault();
    const click = (e: MouseEvent) => {
      const a = (e.target as Element).closest?.("a[href]");
      if (!a || e.metaKey || e.ctrlKey || a.getAttribute("target") === "_blank" || a.getAttribute("href")?.startsWith("#")) return;
      if (!window.confirm(t("save.leave"))) { e.preventDefault(); e.stopPropagation(); }
    };
    window.addEventListener("beforeunload", unload);
    document.addEventListener("click", click, true);
    return () => { window.removeEventListener("beforeunload", unload); document.removeEventListener("click", click, true); };
  }, [dirty, t]);

  return (
    <div className="vy-saveline" data-state={dirty ? "dirty" : saved ? "saved" : "idle"}>
      <span role="status">
        {dirty ? (saving ? t("save.saving") : t("save.notSaved")) : saved ? <><i aria-hidden="true"><Check size={16} strokeWidth={3} /></i>{t("save.saved")}</> : null}
      </span>
      {dirty && <button type="button" className="vy-btn vy-btn-primary" disabled={saving} onClick={onSave}>{t("action.save")}</button>}
    </div>
  );
}
