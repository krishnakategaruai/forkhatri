/* One place that turns a failed request into words a person can read. The server
   sends codes; every sentence comes from the locale files. */

import { ApiError } from "@/lib/api";

type T = (key: string, options?: Record<string, unknown>) => string;

export function errorText(t: T, e: unknown): string {
  // fetch itself failed: no answer from the server at all.
  if (!(e instanceof ApiError)) return t("errors.offline");
  return t(`errors.${e.code}`, { defaultValue: t("errors.generic") });
}

export const errorCode = (e: unknown): string | null => (e instanceof ApiError ? e.code : null);
