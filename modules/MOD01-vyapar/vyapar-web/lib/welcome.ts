// [Neel Ledger 2026-12-20] Boot script for the first-open "Shutter up"
// welcome (app/components/start/WelcomeShutter.tsx). It runs in the root
// layout's <head>, server-rendered beside DISPLAY_BOOT_SCRIPT, so it decides
// before the first paint without a <script> inside the React tree (which
// React does not run on a client render and warns about).
//
// On a full load of the first-run screen, the very first time on this device:
// records the visit, marks <html data-vy-welcome> (the CSS shows the shutter
// from the first paint), and lets a tap or the end of the lift take it away,
// even before React hydrates. Everywhere else it does nothing.
export const WELCOME_KEY = "vyapar.welcome.v1";

export const WELCOME_BOOT_SCRIPT = `(function(){try{if(!/\\/first-run\\/?$/.test(location.pathname))return;var h=document.documentElement;if(localStorage.getItem("${WELCOME_KEY}")){window.__vyWelcome=0;return}localStorage.setItem("${WELCOME_KEY}","1");window.__vyWelcome=1;window.__vyWelcomeAt=performance.now();h.setAttribute("data-vy-welcome","");var f=function(){h.removeAttribute("data-vy-welcome");window.__vyWelcomeSkipped=1;document.removeEventListener("pointerdown",p,true);document.removeEventListener("animationend",a,true)};var p=function(e){if(e.target&&e.target.closest&&e.target.closest("#vy-welcome"))f()};var a=function(e){if(e.target&&e.target.id==="vy-welcome"&&e.animationName!=="vy-welcome-word")f()};document.addEventListener("pointerdown",p,true);document.addEventListener("animationend",a,true)}catch(e){}})();`;
