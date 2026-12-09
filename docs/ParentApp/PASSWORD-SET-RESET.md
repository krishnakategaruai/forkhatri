# Set, change or reset a password (decision P-2, 2026-12-09)

Problem: members who joined by phone code had no way to set a password, and nobody could reset a forgotten one.
Decision: the one-time code the member already receives is the proof of identity; no new vendor is needed for this.

API (identity service, signed-in member only):
- `GET /v1/account/password` gives `has_password` and a masked destination.
- `POST /v1/account/password/code` sends a code to the member's own phone or email (same limits as deletion).
- `PUT /v1/account/password` with `new_password` (10 to 256 characters) plus either `current_password`, or `challenge_id` and `code`. Returns 204. Other sessions stay signed in.

A forgotten password is reset by signing in with a code (always available) and then setting a new one. Checked live on 2026-12-09: too-short 422, wrong code 400, code works 204, change with current password 204, nothing to prove with 422.

Still outside our hands (external vendor blocker): real SMS delivery. Until an SMS provider is connected (`SMS_PROVIDER` setting) codes are shown in development only. The screen to call this from (profile menu, "Password") is not built yet.
