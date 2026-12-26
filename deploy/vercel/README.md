# ForKhatri on one Vercel project

The whole product (entrance, four modules, their APIs) runs as **one** Vercel project on **one** address,
for demonstrations and QA. The branch `mainbackup` keeps the code as it was before this, with every part
deployed separately. Local development (`npm run dev`) and the Docker setup in `deploy/` work as before.

## How it fits together

| Address | What answers |
|---|---|
| `/` | Entrance and hub (`platform/forkhatri-web`) |
| `/mangaly`, `/milavn`, `/vyapar`, `/counsel` | The module websites |
| `/api/identity`, `/api/mangaly`, `/api/milavn`, `/api/vyapar`, `/api/counsel` | The Python APIs |
| no public address | The horoscope calculation; only Mangalya's API can call it |

The APIs reach identity through private Vercel links. Identity reaches the modules' `/internal` routes
(member counts, account deletion) on the project's own address, where they answer only a call that carries
that module's service key; Vercel does not allow links in both directions.

| File | Purpose |
|---|---|
| `/vercel.json` | The services, their addresses and private links (Vercel Services, in beta) |
| `/.vercelignore` | The allow-list: only code listed there is uploaded. A new app folder must be added to it |
| `/requirements.txt` | Python packages for the five APIs |
| `common.py` | Prepares each API for Vercel: settings, address prefix, uploaded files |
| `load_data.py` | Copies the local test data into the hosted database |
| `backup.py` | Saves the hosted database into one encrypted file, checks it and restores it |
| `latency.py` | Reads the request logs and shows p50, p95 and p99 for each route |

Database: one Supabase database. Each service has its own schemas and its own login, so one module still
cannot read another's tables. Uploaded files are kept in the `fk_hosting_<service>` schemas.

## Settings

Kept in `deploy/secrets/vercel.env` (ignored by git) and in the Vercel project. Names only:

`FK_PUBLIC_ORIGIN` (the site's address, for example `https://forkhatri-for-khatri.vercel.app`; change it when a custom domain is added),
`FK_SECRET` (all internal passwords and keys are worked out from it; changing it means loading the data again),
`FK_DB_HOST`, `FK_DB_PORT`, `FK_DB_NAME`, `FK_DB_USER_SUFFIX`, `FK_QA`.
`<SERVICE>__NAME` sets NAME for one service only, for example `COUNSEL__ADMIN_MEMBER_IDS`.
`SUPABASE_DB_PASSWORD` is only for `load_data.py` and is never sent to Vercel.

## Test and Live

Two separate Vercel projects from the same code, each with its own database. The first screen has a
Test / Live choice; a site is **Test** unless `FK_SITE=live` is set.

| Setting | Test (today's site) | Live |
|---|---|---|
| `FK_SITE` | `test` (or nothing) | `live` |
| `FK_OTHER_SITE_URL` | Live's address, once it opens | Test's address |
| `FK_QA` | `true` | `false` |
| `FK_SECRET`, `FK_DB_*` | its own | its own, never Test's |

Live starts from an empty database; `load_data.py` refuses to run when `FK_SITE=live`. **Still to build:**
a loader that creates Live's tables, logins and reference rows without any people. Live cannot open before that,
nor before a real SMS or email provider sends the sign-in codes. Both settings are
read when the site is built, so deploy again after changing them.

## Database updates

New code can need new columns. Apply the files in `sql/` **before** the code that needs them goes out
(26 Dec 2026: Mangalya's Discover and requests and the hub's notices answered 500 on the hosted site; the
likely cause is that December's updates were not applied. `sql/2026-12-updates.sql` applies them for every service).

## Test mode

`FK_QA=true` shows one-time codes on the sign-in screen with a Fill button, and allows Vyapar's test
checkout. **Anyone with the link can then sign in as any member whose phone number or email they know.**
Use it only with test data. Before real members join, set `FK_QA=false`, connect an SMS or email provider,
and start from an empty database.

## Reload the test data

`load_data.py --replace` deletes what QA created on the hosted copy and loads the local data again.

## Backups

`python deploy/vercel/backup.py save <folder>` writes one encrypted file with everything, photos included.
Set `BACKUP_DATABASE_URL` (Supabase: Connect, Session pooler, port 5432) and `BACKUP_PASSPHRASE` first.
Keep the file away from both Supabase and this repository, which is public, and keep the passphrase
separately. Try `restore` into a new, empty database now and then: only a restored backup is proven.

## Going back to an earlier version

Vercel, Deployments, the last good one, **Instant Rollback**. `live check` on GitHub looks at every website
and API after each deployment and once a day, and GitHub emails the owner when one does not answer.
A rollback does not change the database.

## Known limits on Vercel

- Uploads above about 4.5 MB are refused by Vercel.
- Reminders and other timed jobs run only while the app is being used.
- Live chat and call signals stay inside one running instance; with many people at once an update can
  arrive late, until the page refreshes.
- Milavn's test payments are off, because that code allows them only on localhost.
