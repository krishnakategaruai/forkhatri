// Screenshots app screens at phone size in a private headless Chrome (temporary profile, closed at the end).
// Usage: node capture.mjs list.json   list = [{name, persona, url, js?, wait?}]
// Signs in with development sessions only (platform/identity-service/scripts/dev_session.py).
import { spawn, execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "../..");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const list = JSON.parse(readFileSync(process.argv[2], "utf8"));
const profile = mkdtempSync(path.join(os.tmpdir(), "tour-"));
const chrome = spawn("C:/Program Files/Google/Chrome/Application/chrome.exe", ["--headless=new", "--remote-debugging-port=9377", `--user-data-dir=${profile}`, "--no-first-run", "about:blank"], { stdio: "ignore" });

let ws, id = 0;
const waiting = new Map();
const send = (method, params = {}) => new Promise((resolve, reject) => { waiting.set(++id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params })); });

const tokens = {};
const token = (persona) => (tokens[persona] ??= execFileSync(path.join(ROOT, "platform/identity-service/.venv/Scripts/python.exe"),
  [path.join(ROOT, "platform/identity-service/scripts/dev_session.py"), persona, "--cookie-header"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim().replace("Cookie: ", "").split("="));

try {
  let target;
  for (let i = 0; i < 60 && !target; i++) { await sleep(500); try { target = (await (await fetch("http://127.0.0.1:9377/json")).json()).find((t) => t.type === "page"); } catch {} }
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (e) => { const m = JSON.parse(e.data); const w = waiting.get(m.id); if (w) { waiting.delete(m.id); m.error ? w.reject(new Error(m.error.message)) : w.resolve(m.result); } };
  await send("Network.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "light" }] });
  let current;
  for (const s of list) {
    if (s.persona !== current) {
      await send("Network.clearBrowserCookies");
      if (s.persona) { const [name, ...v] = token(s.persona); await send("Network.setCookie", { name, value: v.join("="), domain: "localhost", path: "/" }); }
      current = s.persona;
    }
    await send("Page.navigate", { url: s.url });
    await sleep(s.wait ?? 5000);
    const run = async (expression) => (await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true })).result.value;
    await run("document.querySelectorAll('nextjs-portal').forEach(e => e.remove())");
    if (s.js) { await run(s.js); await sleep(1500); }
    const text = await run("location.pathname + ' | ' + document.body.innerText.replace(/\s+/g, ' ').slice(0, 200)");
    const shot = await send("Page.captureScreenshot", { format: "png", ...(s.full ? { captureBeyondViewport: true, clip: { x: 0, y: 0, width: 1560, height: s.full, scale: 0.8 } } : {}) });
    
    writeFileSync(path.join(HERE, "shots", `${s.name}.png`), Buffer.from(shot.data, "base64"));
    console.log(`${s.name}: ${text}`);
  }
} finally {
  chrome.kill();
  await sleep(800);
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
}
