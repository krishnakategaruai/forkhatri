// Boot script for the first-open welcome story "a walk down the bazaar"
// (app/components/start/WelcomeStreet.tsx). It runs in the root layout's <head>,
// so it decides before the first paint without a <script> inside the React tree.
//
// Opening Vyapar at its home or first-run screen, the very first time on this
// device: records the visit and marks <html data-vy-welcome> (the CSS shows the
// story from the first paint). A tap, a key or the end of the story takes it
// away, even before React hydrates; the tap goes no further, so it never presses
// a button that was under the picture. A link to a post or a profile never shows it.
// ?intro=1 plays it again (for showing the app to someone). Browsers driven by a
// test skip it unless they ask with ?intro=1, so no check waits behind it.
export const WELCOME_KEY = "vyapar.welcome.v2";
/** Whole story, including the lift at the end (art-2026-12.css uses the same). */
export const WELCOME_MS = 4200;

export const WELCOME_BOOT_SCRIPT = `(function(){try{var again=/[?&]intro=1/.test(location.search);if(!again&&(navigator.webdriver||!/^(${(process.env.NEXT_PUBLIC_BASE_PATH ?? "").replace(/\/+$/, "").replace(/\//g, "\\/")})?\\/?(first-run\\/?)?$/.test(location.pathname)))return;if(!again&&localStorage.getItem("${WELCOME_KEY}"))return;localStorage.setItem("${WELCOME_KEY}","1");var h=document.documentElement;window.__vyWelcomeAt=performance.now();h.setAttribute("data-vy-welcome","");var f=function(){h.removeAttribute("data-vy-welcome");document.removeEventListener("click",c,true);document.removeEventListener("keydown",f,true)};var c=function(e){e.preventDefault();e.stopPropagation();f()};document.addEventListener("click",c,true);document.addEventListener("keydown",f,true);setTimeout(f,${WELCOME_MS})}catch(e){}})();`;
