# Samaj Notices: notices between Samajs

**Owner decision (20 December 2026):** any listed Samaj can send information to all the
other Samajs. Notices go *between* Samajs, not only from the central committee.

## What it does

- **Who sends:** a Samaj, through its office bearers. Anyone who holds a Samaj office
  (`chapter_head` or `chapter_secretary` in `governance.role_assignment`) can send on behalf
  of that Samaj, and only that Samaj. The national office (president, secretary, owner)
  sends on behalf of the central committee. Ordinary members can't send.
- **Who receives:** by default the office bearers of every Samaj ("All Samajs").
  "Choose Samajs" narrows the audience to chosen Samajs, and "Samaj heads only" narrows it
  to heads. The sending Samaj and the sender never receive their own notice. Suspended
  members and archived Samajs are left out.
- **How it reads:** the Samaj comes first, then the person: *From Hyderabad Samaj · sent by
  Ravi Kumar Khatri*. The text is what the sender wrote. Every label around it is in the
  reader's language (en, hi, te, mr, kn).
- **Where it arrives:** under the bell on the ForKhatri entrance. A badge shows the unread
  count, and opening a notice marks it read. A WhatsApp/SMS nudge ("Hyderabad Samaj sent a
  Samaj notice … open ForKhatri") goes out through the shared messaging utility once a
  vendor is chosen.
- **Members of a Samaj:** the app doesn't hold Samaj membership lists, so a Samaj head
  passes the notice on with **Share with my Samaj members**. This opens the phone's share
  sheet (WhatsApp) with the notice text, and the share is recorded.
- **Sender's view** (`/admin/notices`):
  - compose, with a live count of who it reaches and a preview
  - the Samaj's sent list with read counts ("1 of 3 read")
  - who has and hasn't read each notice: names and Samaj only, never a phone or email
  - **Remind** for the people who haven't read it

## Safety rules (enforced in `app/components/notices/interface.py`)

| Rule | Setting (identity `.env`) | Default |
|---|---|---|
| Notices per Samaj per day (IST); the central committee counts as one Samaj | `NOTICES_DAILY_LIMIT_PER_SAMAJ` | 3 |
| The same text from the same Samaj is refused within | `NOTICES_DUPLICATE_WINDOW_MINUTES` | 60 |
| A reminder at most every | `NOTICES_REMIND_GAP_HOURS` | 12 |
| Outbound channel and adapter (shared messaging) | `NOTICES_OUTBOUND_CHANNEL`, `NOTICES_OUTBOUND_SENDER` | `whatsapp`, `disabled` |
| Link in the nudge | `ENTRANCE_URL` | `http://localhost:3100` |

Every send, reminder and share is written to `governance.audit_event` in the same
transaction: `notice.sent`, `notice.reminded`, `notice.shared`. Sends for one Samaj are
serialised with an advisory lock, so two office bearers can't both get under the daily limit.

## Data (migration `db/migrations/009-samaj-notices.sql`)

- `governance.notice`: sender, `sender_chapter` (NULL = central committee), title (3–120),
  body (3–2000), optional `https://` link, audience `{chapters, roles}`, text hash, time.
- `governance.notice_recipient`: one row per person reached: `delivered_at`, `read_at`,
  `forwarded_at` (shared with members), `reminded_at`, and `outbound` (`sent`,
  `not_configured`, `no_phone`, `failed`, `pending`).

## API

| Method | Path | Who |
|---|---|---|
| GET | `/v1/admin/notices/compose` | `notices.send`: Samajs you can send for, today's count, every Samaj with its number of office bearers |
| POST | `/v1/admin/notices/audience` | how many office bearers (and Samajs) a choice reaches |
| POST | `/v1/admin/notices` | send `{as_samaj, chapters, roles, title, body, link}`; `as_samaj` is a chapter key or `central` |
| GET | `/v1/admin/notices` | notices sent by your Samajs, with read and share counts |
| GET | `/v1/admin/notices/{id}` | recipients: name, Samaj, read, shared, outbound |
| POST | `/v1/admin/notices/{id}/remind` | remind the people who haven't read it |
| GET | `/v1/notices` | any signed-in member: my notices, unread count, `can_share` |
| GET | `/v1/notices/unread-count` | the bell's badge |
| POST | `/v1/notices/{id}/read` | mark read |
| POST | `/v1/notices/{id}/share` | Samaj head only: record a share with their members |

Error codes: `notice_daily_limit` (429), `notice_duplicate` (409), `notice_no_audience`
(422), `notice_reminded_recently` (429), `notice_not_found` (404), `admin_forbidden`
(403, not an office bearer of that Samaj).

## Open items

- **Vendor:** the WhatsApp/SMS nudge waits for a WhatsApp vendor with an approved template
  per language, or SMS with a DLT template (`shared/forkhatri-integrations/BACKLOG.md` B9).
  Until then the notice is in the app only, and the sender's view says so.
- **Samaj membership:** members aren't linked to a Samaj in the platform. When they are,
  "Share with my Samaj members" can also deliver inside the app.

## Development data

`scripts/seed_dev_members.py` and `scripts/seed_dev_governance.py` seed these office bearers:

| Samaj | Office bearers | Personas |
|---|---|---|
| Hyderabad | Ravi Kumar Khatri (head), Sunita Khatri (secretary) | `samaj-hyderabad-head`, `samaj-hyderabad-secretary` |
| Telangana | Prakash Khatri (head) | `samaj-telangana-head` |
| Warangal | Kavitha Khatri (head) | `samaj-warangal-head` |
| Visakhapatnam | Venkatesh Khatri (head) | `samaj-vizag-head` |

Andhra Pradesh has no office bearers, so appointing one is still tested through the console.

Tests: `tests/integration/test_notices_db.py` (run with `IDENTITY_DB_TESTS=1`).
