// [Motion 2026-12-21] iPhone Safari only applies :active (and so every
// press spring in the app) when the page has a touchstart listener. One
// empty, passive listener on the document turns press feedback on for
// every button, card and tab at once, with no cost to scrolling.
export const PRESS_BOOT_SCRIPT = `(function(){try{document.addEventListener("touchstart",function(){},{passive:true})}catch(e){}})();`;
