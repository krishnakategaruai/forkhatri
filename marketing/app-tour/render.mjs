// Renders vyapar.mp4 and counsel.mp4 from tour.json, shots/ and voice/ in a private headless Chrome.
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile, writeFile } from "node:fs/promises";
import { mkdtempSync, rmSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const TYPES = { ".html": "text/html", ".json": "application/json", ".png": "image/png", ".mp3": "audio/mpeg" };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let done;
const server = createServer(async (req, res) => {
  const url = new URL(req.url, "http://x");
  if (req.method === "POST") {
    const parts = []; for await (const p of req) parts.push(p);
    const name = url.searchParams.get("v") === "counsel" ? "counsel" : "vyapar";
    await writeFile(path.join(HERE, `${name}.mp4`), Buffer.concat(parts));
    res.end(); done?.(); return;
  }
  const file = path.join(HERE, path.normalize(url.pathname).replace(/^[\\/]+/, ""));
  try { if (!file.startsWith(HERE)) throw 0; const body = await readFile(file); res.writeHead(200, { "Content-Type": TYPES[path.extname(file)] ?? "application/octet-stream" }); res.end(body); }
  catch { res.writeHead(404); res.end(); }
}).listen(8767, "127.0.0.1");

for (const v of process.argv.slice(2)) {
  const profile = mkdtempSync(path.join(os.tmpdir(), "render-"));
  const saved = new Promise((r) => (done = r));
  const chrome = spawn("C:/Program Files/Google/Chrome/Application/chrome.exe", ["--headless=new", "--remote-debugging-port=9378", `--user-data-dir=${profile}`, "--no-first-run", `http://127.0.0.1:8767/tour.html?v=${v}`], { stdio: "ignore" });
  const ok = await Promise.race([saved.then(() => true), sleep(480000).then(() => false)]);
  console.log(v, ok ? "saved" : "timed out");
  chrome.kill(); await sleep(1000);
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
}
server.close();
process.exit(0);
