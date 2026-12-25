"use client";

/** Shown once to a signed-in member who has not agreed to the current privacy policy. */
import { useState, type FormEvent } from "react";
import { ApiError, identity, NetworkError, type Member } from "@/lib/api";
import { errorText, type Translate } from "@/lib/i18n";
import { POLICY_VERSION } from "@/lib/policy";
import Agreement from "./Agreement";

type Props = { t: Translate; member: Member; onAgreed: () => void; onSignOut: () => void; onDelete: () => void };

export default function AgreementGate({ t, member, onAgreed, onSignOut, onDelete }: Props) {
  const [ticks, setTicks] = useState({ adult: false, policy: false });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    if (!ticks.adult || !ticks.policy) {
      setError(t("agreeBoth"));
      return;
    }
    setBusy(true);
    try {
      await identity.agree(POLICY_VERSION);
      onAgreed();
    } catch (caught) {
      setError(caught instanceof ApiError ? errorText(t, caught.code) : t(caught instanceof NetworkError ? "err_network" : "err_unknown"));
      setBusy(false);
    }
  }

  return (
    <main id="main" className="gate" tabIndex={-1}>
      <form className="gate-form" onSubmit={submit}>
        <h1>{t("gateTitle", { name: member.display_name })}</h1>
        <p>{t("gateText")}</p>
        <Agreement
          t={t}
          value={ticks}
          onChange={(next) => {
            setTicks(next);
            setError(null);
          }}
        />
        <p role="alert" className="gate-error">
          {error}
        </p>
        <button type="submit" className="btn-primary" aria-busy={busy}>
          {busy ? t("saving") : t("gateContinue")}
        </button>
        <div className="gate-other">
          <button type="button" className="btn-ghost" onClick={onSignOut}>
            {t("signOut")}
          </button>
          <button type="button" className="btn-ghost" onClick={onDelete}>
            {t("deleteAccount")}
          </button>
        </div>
      </form>
    </main>
  );
}
