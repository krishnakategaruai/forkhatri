"use client";

// Every screen needs a signed-in member. Signed out, the sign-in screen shows
// in place, so the address is kept and the person lands where they were going.
import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "@/lib/sdk";
import { useSdk } from "@/lib/sdk/react";
import type { Account } from "@/lib/sdk/domains/accounts";
import { AccountProvider } from "@/lib/account";
import AuthScreen from "./AuthScreen";
import { BottomTabs, TopNav } from "./Nav";

export default function AccountGate({ children }: { children: React.ReactNode }) {
  const sdk = useSdk();
  const { t } = useTranslation("lc");
  const [account, setAccount] = useState<Account | null>(null);
  const [state, setState] = useState<"loading" | "in" | "out" | "failed">("loading");

  const load = useCallback(async () => {
    try {
      setAccount(await sdk.account.get());
      setState("in");
    } catch (e) {
      setState(e instanceof ApiError && e.status === 401 ? "out" : "failed");
    }
  }, [sdk]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  const value = useMemo(
    () =>
      account && {
        account,
        setAccount,
        signOut: async () => {
          await sdk.account.signOut();
          window.location.assign("/"); // a full load drops everything the last person had on screen
        },
      },
    [account, sdk],
  );

  if (state === "loading") return <div className="lc-boot" role="status" aria-label={t("auth.loading")} />;
  if (state === "failed")
    return (
      <div className="lc-boot">
        <p>{t("auth.offline")}</p>
        <button type="button" className="vy-btn vy-btn-secondary" onClick={() => void load()}>{t("auth.retry")}</button>
      </div>
    );
  if (state === "out" || !value) return <AuthScreen onDone={load} />;
  return (
    <AccountProvider value={value}>
      <TopNav />
      {children}
      <BottomTabs />
    </AccountProvider>
  );
}
