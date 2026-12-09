"use client";

// Who is signed in, and which currency the amounts on screen are in.
// useCurrency() is the member's own currency, except inside a <CurrencyScope>:
// every screen about one post, proposal or contract sets that item's currency.
import { createContext, useContext } from "react";
import type { Account } from "@/lib/sdk/domains/accounts";

interface AccountState {
  account: Account;
  setAccount: (next: Account) => void;
  signOut: () => Promise<void>;
}

const AccountContext = createContext<AccountState | null>(null);
const CurrencyContext = createContext<string | null>(null);
const CurrencyPickContext = createContext<((code: string) => void) | null>(null);

export function AccountProvider({ value, children }: { value: AccountState; children: React.ReactNode }) {
  return <AccountContext.Provider value={value}>{children}</AccountContext.Provider>;
}

export function useAccount(): AccountState {
  const v = useContext(AccountContext);
  if (!v) throw new Error("useAccount needs a signed-in member");
  return v;
}

/** `onPick` lets the person change the currency from inside the amount field (a new post). */
export function CurrencyScope({ currency, onPick, children }: { currency: string | null | undefined; onPick?: (code: string) => void; children: React.ReactNode }) {
  const outer = useContext(CurrencyContext);
  return (
    <CurrencyContext.Provider value={currency ?? outer}>
      <CurrencyPickContext.Provider value={onPick ?? null}>{children}</CurrencyPickContext.Provider>
    </CurrencyContext.Provider>
  );
}

export function useCurrencyPick() {
  return useContext(CurrencyPickContext);
}

export function useCurrency(): string {
  const scoped = useContext(CurrencyContext);
  const account = useContext(AccountContext);
  return scoped ?? account?.account.currency ?? "USD";
}

/** What LetsConnect itself charges in (boosts, plans, campaigns). */
export function usePlatformCurrency(): string {
  return useContext(AccountContext)?.account.platform_currency ?? "USD";
}
