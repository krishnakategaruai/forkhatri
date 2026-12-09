// The web app's own SDK instance: the API at NEXT_PUBLIC_API_URL, signed in with
// LetsConnect's own session cookie.
import { createLetsConnectSdk, type LetsConnectSdk } from "./index";
import { cookieSessionAuth } from "./auth";

// "/" means the API answers on the web app's own address (tunnel mode).
export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8020").replace(/[/]$/, "");
export const LANGUAGE_STORAGE_KEY = "letsconnect.language";

/** The language on screen, as the i18n provider saved it. */
export function storedLanguage(): string {
  if (typeof window === "undefined") return "en";
  try {
    // The cookie is the language the page was rendered in (and the provider
    // keeps it in step), so API labels match the screen from the first call.
    const cookie = document.cookie.match(/(?:^|; )letsconnect_lang=([^;]*)/)?.[1];
    if (cookie === "en" || cookie === "hi" || cookie === "te" || cookie === "mr" || cookie === "kn") return cookie;
    return window.localStorage.getItem(LANGUAGE_STORAGE_KEY) ?? "en";
  } catch {
    return "en";
  }
}

export const defaultSdk: LetsConnectSdk = createLetsConnectSdk({
  baseUrl: API_URL,
  auth: cookieSessionAuth(),
  language: storedLanguage,
});
