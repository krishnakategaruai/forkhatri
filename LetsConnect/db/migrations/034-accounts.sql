-- 034 - LetsConnect's own accounts. LetsConnect has no parent platform, so it
-- signs people in itself. Credentials and sessions live in their own schema;
-- the runtime role (letsconnect_app) has NO access to the tables and can only
-- call the functions below. Passwords arrive already hashed (scrypt) and
-- session tokens arrive as SHA-256 hashes. Additive and idempotent.
CREATE SCHEMA IF NOT EXISTS letsconnect_accounts;
REVOKE ALL ON SCHEMA letsconnect_accounts FROM PUBLIC;
GRANT USAGE ON SCHEMA letsconnect_accounts TO letsconnect_app;

ALTER TABLE letsconnect_identity.members
  ADD COLUMN IF NOT EXISTS country  char(2),
  ADD COLUMN IF NOT EXISTS currency char(3) NOT NULL DEFAULT 'USD',
  ADD COLUMN IF NOT EXISTS timezone text NOT NULL DEFAULT 'UTC';

CREATE TABLE IF NOT EXISTS letsconnect_accounts.accounts (
  member_id      text PRIMARY KEY REFERENCES letsconnect_identity.members(id) ON DELETE CASCADE,
  email          text NOT NULL,
  password_hash  text NOT NULL,
  email_verified boolean NOT NULL DEFAULT false,
  created_at     timestamptz NOT NULL DEFAULT now(),
  last_login_at  timestamptz
);
CREATE UNIQUE INDEX IF NOT EXISTS accounts_email_key ON letsconnect_accounts.accounts (lower(email));

CREATE TABLE IF NOT EXISTS letsconnect_accounts.sessions (
  token_hash  text PRIMARY KEY,
  member_id   text NOT NULL REFERENCES letsconnect_accounts.accounts(member_id) ON DELETE CASCADE,
  created_at  timestamptz NOT NULL DEFAULT now(),
  expires_at  timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_member_idx ON letsconnect_accounts.sessions (member_id);
ALTER TABLE letsconnect_accounts.accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE letsconnect_accounts.sessions ENABLE ROW LEVEL SECURITY;

-- false when the email already has an account (nothing is written).
CREATE OR REPLACE FUNCTION letsconnect_accounts.create_account(
  p_member_id text, p_email text, p_password_hash text, p_display_name text,
  p_language text, p_country text, p_currency text, p_timezone text
) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = letsconnect_accounts, pg_temp AS $$
BEGIN
  INSERT INTO letsconnect_identity.members (id, display_name, language, country, currency, timezone)
  VALUES (p_member_id, p_display_name, p_language, p_country, p_currency, p_timezone);
  INSERT INTO letsconnect_accounts.accounts (member_id, email, password_hash) VALUES (p_member_id, p_email, p_password_hash);
  RETURN true;
EXCEPTION WHEN unique_violation THEN
  RETURN false;  -- the block's savepoint also undoes the member row
END $$;

CREATE OR REPLACE FUNCTION letsconnect_accounts.find_login(p_email text)
RETURNS TABLE (member_id text, password_hash text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_accounts, pg_temp AS $$
  SELECT a.member_id, a.password_hash FROM letsconnect_accounts.accounts a
    JOIN letsconnect_identity.members m ON m.id = a.member_id
   WHERE lower(a.email) = lower(p_email) AND m.deleted_at IS NULL AND NOT m.anonymized;
$$;

CREATE OR REPLACE FUNCTION letsconnect_accounts.open_session(p_token_hash text, p_member_id text, p_days int)
RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = letsconnect_accounts, pg_temp AS $$
  DELETE FROM letsconnect_accounts.sessions WHERE member_id = p_member_id AND expires_at < now();
  INSERT INTO letsconnect_accounts.sessions (token_hash, member_id, expires_at)
  VALUES (p_token_hash, p_member_id, now() + make_interval(days => p_days));
  UPDATE letsconnect_accounts.accounts SET last_login_at = now() WHERE member_id = p_member_id;
$$;

CREATE OR REPLACE FUNCTION letsconnect_accounts.resolve_session(p_token_hash text)
RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_accounts, pg_temp AS $$
  SELECT s.member_id FROM letsconnect_accounts.sessions s
    JOIN letsconnect_identity.members m ON m.id = s.member_id
   WHERE s.token_hash = p_token_hash AND s.expires_at > now() AND m.deleted_at IS NULL AND NOT m.anonymized;
$$;

CREATE OR REPLACE FUNCTION letsconnect_accounts.close_session(p_token_hash text)
RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = letsconnect_accounts, pg_temp AS $$
  DELETE FROM letsconnect_accounts.sessions WHERE token_hash = p_token_hash;
$$;

-- The signed-in member's own email, for the account menu.
CREATE OR REPLACE FUNCTION letsconnect_accounts.my_email()
RETURNS text
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_accounts, pg_temp AS $$
  SELECT email FROM letsconnect_accounts.accounts WHERE member_id = current_setting('letsconnect.authz_context', true);
$$;

REVOKE ALL ON ALL TABLES IN SCHEMA letsconnect_accounts FROM PUBLIC, letsconnect_app;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA letsconnect_accounts FROM PUBLIC;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA letsconnect_accounts TO letsconnect_app;
