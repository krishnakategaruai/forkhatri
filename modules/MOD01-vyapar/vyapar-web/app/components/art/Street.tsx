"use client";

// The bazaar street above the greeting: the shops of the start film under the sky
// of the hour in India (morning, day, evening, night); the dark theme always has
// the night. Decoration only. Made by docs/start-film/row.py.
import { useSyncExternalStore } from "react";
import { BASE_PATH } from "@/lib/base-path";

type Sky = "morning" | "day" | "evening" | "night";
function skyNow(): Sky {
  const theme = document.documentElement.dataset.theme;
  if (theme === "dark" || (theme !== "light" && matchMedia("(prefers-color-scheme: dark)").matches)) return "night";
  const h = Number(new Intl.DateTimeFormat("en-GB", { hour: "2-digit", hourCycle: "h23", timeZone: "Asia/Kolkata" }).format(new Date()));
  return h < 5 || h >= 19 ? "night" : h < 9 ? "morning" : h < 16 ? "day" : "evening";
}
function watch(cb: () => void) {
  const id = setInterval(cb, 60_000);
  const theme = new MutationObserver(cb);
  theme.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  const dark = matchMedia("(prefers-color-scheme: dark)");
  dark.addEventListener("change", cb);
  return () => {
    clearInterval(id);
    theme.disconnect();
    dark.removeEventListener("change", cb);
  };
}

export default function Street() {
  // The server cannot know the hour the page is looked at, so it draws no street
  // (only its plain ground colour) and the right one comes with the page.
  const sky = useSyncExternalStore<Sky | null>(watch, skyNow, () => null);
  return (
    <div className="vy-street" data-sky={sky ?? undefined} aria-hidden="true">
      {/* eslint-disable-next-line @next/next/no-img-element -- one picture, already at its size */}
      {sky && <img key={sky} src={`${BASE_PATH}/art/street-${sky}.webp`} width={1680} height={420} alt="" fetchPriority="high" draggable={false} />}
    </div>
  );
}
