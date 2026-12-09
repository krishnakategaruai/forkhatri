// Puts LetsConnect on one public https link (Cloudflare quick tunnel).
//   npm run tunnel:letsconnect      (from the repository root; Ctrl+C stops it)
// Builds the web app, opens the tunnel, then starts the API and the web app
// with settings for that link. No .env file is changed. The link is new on
// every run. Ports 3020 and 8020 must be free: stop `npm run dev:letsconnect` first.
import { spawn } from "node:child_process";
import net from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const WEB = path.join(ROOT, "web");
const SERVICE = path.join(ROOT, "service");
const WIN = process.platform === "win32";
const PYTHON = path.join(SERVICE, ".venv", WIN ? "Scripts/python.exe" : "bin/python");
const NEXT = path.join(WEB, "node_modules/next/dist/bin/next");
const API = "http://127.0.0.1:8020";
const webEnv = { ...process.env, LC_DIST_DIR: ".next-tunnel", LC_API_PROXY: API, NEXT_PUBLIC_API_URL: "/" };

const children = [];
let stopping = false;
function stop(code = 0) {
  if (stopping) return;
  stopping = true;
  for (const c of children) c.kill();
  setTimeout(() => process.exit(code), 500);
}
process.on("SIGINT", () => stop());
process.on("SIGTERM", () => stop());

function start(name, cmd, args, options) {
  const child = spawn(cmd, args, { stdio: "inherit", windowsHide: true, ...options });
  children.push(child);
  child.on("error", (e) => { console.error(`${name}: ${e.message}`); stop(1); });
  child.on("exit", (code) => { if (!stopping) { console.error(`${name} stopped (${code}).`); stop(1); } });
  return child;
}

const portBusy = (port) => new Promise((resolve) => {
  const s = net.connect(port, "127.0.0.1");
  s.once("connect", () => { s.destroy(); resolve(true); });
  s.once("error", () => resolve(false));
});

for (const port of [3020, 8020]) {
  if (await portBusy(port)) {
    console.error(`Port ${port} is in use. Stop the running LetsConnect first.`);
    process.exit(1);
  }
}

const built = await new Promise((resolve) => {
  spawn(process.execPath, [NEXT, "build"], { cwd: WEB, env: webEnv, stdio: "inherit", windowsHide: true }).on("exit", resolve);
});
if (built !== 0) process.exit(1);

// `--config` keeps a named tunnel's own config file, if there is one, out of this.
const tunnel = start("cloudflared", "cloudflared", ["tunnel", "--config", WIN ? "NUL" : "/dev/null", "--no-autoupdate", "--url", "http://127.0.0.1:3020"], { stdio: ["ignore", "ignore", "pipe"] });
const url = await new Promise((resolve) => {
  let seen = "";
  const timer = setTimeout(() => { console.error(`No tunnel link after 60 seconds.\n${seen}`); stop(1); }, 60_000);
  tunnel.stderr.on("data", (chunk) => {
    seen = (seen + chunk).slice(-8000);
    const found = seen.match(/https:\/\/(?!api\.)[a-z0-9-]+\.trycloudflare\.com/);
    if (found) { clearTimeout(timer); resolve(found[0]); }
  });
});

start("api", PYTHON, ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8020"], {
  cwd: SERVICE,
  env: { ...process.env, WEB_ORIGIN: url, SESSION_COOKIE_SECURE: "true", DEV_MODE: "false" },
});
start("web", process.execPath, [NEXT, "start", "-H", "127.0.0.1", "-p", "3020"], { cwd: WEB, env: webEnv });
console.log(`\nLetsConnect is public at ${url}\nCtrl+C stops it.\n`);
