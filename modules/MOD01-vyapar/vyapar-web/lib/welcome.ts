// Boot script for the start film (app/components/start/WelcomeFilm.tsx). It runs
// in the root layout's <head>, so it decides before the first paint without a
// <script> inside the React tree, and the film starts before React has loaded.
//
// Opening Vyapar at its home or first-run screen, the very first time on this
// device: records the visit and sets <html data-vy-welcome>, whose value says
// where the story is and drives the CSS (art-2026-12.css):
//   ""      the first picture is up, the film is on its way
//   "play"  the film runs, the words follow it
//   "still" no film: reduced motion, data saver, or it could not start in time
//   "end"   the light fills the screen and opens on the app
// A tap or a key ends it at once; the tap goes no further, so it never presses a
// button that was under the picture. A link to a post or a profile never shows it.
// ?intro=1 plays it again (for showing the app to someone). Browsers driven by a
// test skip it unless they ask with ?intro=1, so no check waits behind it.
export const WELCOME_KEY = "vyapar.welcome.v3";
/** Longest wait for the film to start before the still picture takes over. */
export const WELCOME_WAIT_MS = 2500;
/** How long the still picture stays. */
export const WELCOME_STILL_MS = 2200;
/** Second of the film at which the light takes over. */
export const WELCOME_LIGHT_AT = 4.5;
/** Length of that ending; the CSS uses the same. */
export const WELCOME_END_MS = 800;

const BASE = (process.env.NEXT_PUBLIC_BASE_PATH ?? "").replace(/\/+$/, "");

export const WELCOME_BOOT_SCRIPT = `(function(){try{
var again=/[?&]intro=1/.test(location.search);
if(!again&&(navigator.webdriver||!/^(${BASE.replace(/\//g, "\\/")})?\\/?(first-run\\/?)?$/.test(location.pathname)))return;
if(!again&&localStorage.getItem("${WELCOME_KEY}"))return;
localStorage.setItem("${WELCOME_KEY}","1");
var h=document.documentElement,A="data-vy-welcome",v=null,over=false,T=[];
var set=function(s){h.setAttribute(A,s)};
var later=function(f,ms){T.push(setTimeout(f,ms))};
var gone=function(){over=true;T.forEach(clearTimeout);h.removeAttribute(A);if(v){v.pause();v.removeAttribute("src");v.load();v.remove();window.__vyFilm=undefined}
document.removeEventListener("click",tap,true);document.removeEventListener("keydown",gone,true)};
var tap=function(e){e.preventDefault();e.stopPropagation();gone()};
var end=function(){if(over||h.getAttribute(A)==="end")return;set("end");later(gone,${WELCOME_END_MS})};
var still=function(){if(over||h.getAttribute(A)!=="")return;if(v){v.pause();v.remove();window.__vyFilm=undefined}set("still");later(end,${WELCOME_STILL_MS})};
set("");
document.addEventListener("click",tap,true);document.addEventListener("keydown",gone,true);
var net=navigator.connection||{};
if(matchMedia("(prefers-reduced-motion: reduce)").matches||net.saveData||/2g/.test(net.effectiveType||"")){still();return}
v=document.createElement("video");v.muted=true;v.defaultMuted=true;v.playsInline=true;v.setAttribute("playsinline","");v.setAttribute("muted","");v.preload="auto";v.disablePictureInPicture=true;v.tabIndex=-1;
v.src="${BASE}/start/"+(matchMedia("(min-aspect-ratio: 1/1)").matches?"wide":"phone")+".mp4";
window.__vyFilm=v;
v.addEventListener("playing",function(){if(!over&&h.getAttribute(A)==="")set("play")});
v.addEventListener("timeupdate",function(){if(v&&v.currentTime>=${WELCOME_LIGHT_AT})end()});
v.addEventListener("ended",end);v.addEventListener("error",still);
var put=function(){if(over)return;var s=document.getElementById("vy-film");if(!s)return still();s.appendChild(v);var p=v.play();if(p&&p.catch)p.catch(function(){if(v&&v.isConnected)still()})};
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",put);else put();
later(still,${WELCOME_WAIT_MS});
later(end,${WELCOME_WAIT_MS}+6500);
}catch(e){document.documentElement.removeAttribute("data-vy-welcome")}})();`;
