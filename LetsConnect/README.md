# LetsConnect

LetsConnect helps people find work, hire and reach customers, nearby or anywhere in the world. It started as a copy of Vyapar (`modules/MOD01-vyapar`) and is now separate: it has its own accounts, database, ports and design, and needs nothing from ForKhatri. A fix made in one is not in the other until someone copies it.

| Folder | What it is | Port |
|---|---|---|
| `web/` | Next.js web app. LetsConnect's own shell, home and sign-in are in `web/app/lc/`. | 3020 |
| `service/` | FastAPI service | 8020 |
| `db/` | Postgres migrations and reference data (database `letsconnect`) | 5433 |
| `mcp/` | Optional server that lets AI agents use the API | |

## Set up

```bash
cd LetsConnect/db && cp .env.example .env      # fill in the passwords
./init.sh                                      # creates the database, safe to re-run
cd ../service && cp .env.example .env          # same app password as db/.env
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt
cd ../web && cp .env.example .env.local && npm ci
```

## Run

From the repository root, `npm run dev:letsconnect` starts both. Then open http://localhost:3020.

For a public link (phones, showing someone), stop that and run `npm run tunnel:letsconnect`. It needs `cloudflared`, changes no `.env` file, and prints a new link each run. While it runs, sign in through the link, not localhost. `scripts/start-tunnels.ps1` (ForKhatri's tunnels) stops every `cloudflared` process, this one included.

Example people and posts, created through the real sign-up and posting calls:

```bash
cd LetsConnect/service
.venv/Scripts/python scripts/seed_demo.py --password <a development password>
```

They sign in as `daniel@letsconnect.example`, `amara@letsconnect.example` and so on (see the script).

## Rules worth knowing

- **Money:** amounts are integers in hundredths of the currency's main unit, in columns that end in `_paise`. Every price keeps the currency it was written in. Nothing is converted, and amounts in different currencies are never compared. Currencies are listed in `service/app/money.py` and `web/lib/money.ts`; keep the two in step.
- **Places:** `service/app/geo.py` holds city centres. A city that isn't listed still works as text, but has no distance.
- **Sign-in:** email and password, with a 30-day `lc_session` cookie. Set `SESSION_COOKIE_SECURE=true` in any real deployment.

## Before launch

- Email: confirm addresses and reset forgotten passwords. Neither exists yet; both need an email provider.
- Payments: `PAYMENT_GATEWAY=dev_sandbox` moves no real money.
- The terms and privacy notice in `db/reference.sql` are drafts for a lawyer to replace.
- Call hours are in UTC, not each person's own time zone.
- Reading a post from plain text and the voice interview still follow Indian amounts and languages.
