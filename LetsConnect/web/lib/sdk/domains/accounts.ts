import type { LetsConnectClient } from "../client";

export interface Account {
  member_id: string;
  name: string;
  email: string | null;
  country: string | null;
  currency: string;
  timezone: string;
  platform_currency: string;
  /** Round monthly amounts for a pay filter, in the member's currency. */
  pay_steps: number[];
}
export interface Regions {
  /** ISO country code -> the currency it starts with. */
  countries: Record<string, string>;
  currencies: { code: string; symbol: string }[];
}
export interface SignUpInput {
  name: string;
  email: string;
  password: string;
  country: string | null;
  timezone: string | null;
}

export const accountApi = (c: LetsConnectClient) => ({
  get: () => c.get<Account>("/v1/account"),
  update: (body: Partial<Pick<Account, "name" | "country" | "currency" | "timezone">>) => c.patch<Account>("/v1/account", body),
  regions: () => c.get<Regions>("/v1/account/regions"),
  signUp: (body: SignUpInput) => c.post<{ ok: boolean }>("/v1/account/sign-up", body),
  signIn: (body: { email: string; password: string }) => c.post<{ ok: boolean }>("/v1/account/sign-in", body),
  signOut: () => c.post<{ ok: boolean }>("/v1/account/sign-out"),
});
