"use client";

// [FR74] The worker's own switch: let people nearby call without a request
// first. Off until they turn it on; saved at once, and it says exactly what
// is shared. When it can't be turned on, the reason is shown instead.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useSdk } from "@/lib/sdk/react";
import { useResource } from "@/app/hooks/useResource";
import { errorText } from "@/app/hooks/trade";

export default function DirectCallsSwitch() {
  const { t } = useTranslation(["contact", "common"]);
  const sdk = useSdk();
  const res = useResource(() => sdk.contact.directCalls(), [sdk]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const d = res.data;
  if (!d) return null;

  async function toggle(on: boolean) {
    setBusy(true);
    setError(null);
    try {
      res.setData(await sdk.contact.setDirectCalls(on));
    } catch (e) {
      setError(errorText(e, t("common:state.actionFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="vy-card vy-acct-card" style={{ gap: 8, marginBottom: 16 }}>
      <label className="vy-toggle-row">
        <strong>{t("contact:direct.switch")}</strong>
        <input type="checkbox" role="switch" checked={d.on} disabled={busy || (!d.on && !d.can_turn_on)} onChange={(e) => void toggle(e.target.checked)} />
      </label>
      <p className="vy-muted">{t("contact:direct.switchHint")}</p>
      {d.reason && <p className="vy-contact-reason">{t(`contact:direct.cannot.${d.reason}`)}</p>}
      {error && <p className="vy-error" role="alert">{error}</p>}
    </div>
  );
}
