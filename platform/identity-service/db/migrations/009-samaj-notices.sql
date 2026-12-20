-- =============================================================================
-- 009 — Samaj Notices: notices BETWEEN Samajs. Any listed Samaj (a chapter), through
-- its office bearers, can send a notice to the office bearers of every other Samaj
-- (docs/ParentApp/SAMAJ-NOTICES.md). The central committee can send too.
--
--   notice            what was sent, by whom, to which audience (chapters and/or roles)
--   notice_recipient  one row per person it reached: delivered, read, forwarded, reminded,
--                     and how the message outside the app went (WhatsApp/SMS through the
--                     shared messaging utility; 'not_configured' until a vendor is chosen)
--
-- A chapter head who forwards a notice adds rows for the office bearers of the chapters
-- under theirs (via_member_id = the head). Text is what the sender wrote, shown as written.
-- Every send, forward and reminder is also written to governance.audit_event.
--
-- Run as identity_owner. Idempotent.
-- =============================================================================

CREATE TABLE IF NOT EXISTS governance.notice (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sender_id    uuid NOT NULL REFERENCES identity.member(id),
  -- The Samaj the notice is sent on behalf of; NULL = the central committee.
  sender_chapter text REFERENCES governance.chapter(key),
  title        text NOT NULL CHECK (char_length(btrim(title)) BETWEEN 3 AND 120),
  body         text NOT NULL CHECK (char_length(btrim(body)) BETWEEN 3 AND 2000),
  link         text CHECK (link IS NULL OR (char_length(link) <= 300 AND link ~ '^(https://|/)')),
  -- {"chapters": [...keys], "roles": [...role keys]}; both empty = every office bearer.
  audience     jsonb NOT NULL DEFAULT '{}'::jsonb,
  -- Lower-cased, whitespace-collapsed title + body, hashed: the same text twice within
  -- the duplicate window is refused.
  text_hash    text NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_notice_sender ON governance.notice (sender_id, created_at DESC);
ALTER TABLE governance.notice ADD COLUMN IF NOT EXISTS sender_chapter text REFERENCES governance.chapter(key);
CREATE INDEX IF NOT EXISTS idx_notice_chapter ON governance.notice (sender_chapter, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notice_created ON governance.notice (created_at DESC);

CREATE TABLE IF NOT EXISTS governance.notice_recipient (
  notice_id      uuid NOT NULL REFERENCES governance.notice(id),
  member_id      uuid NOT NULL REFERENCES identity.member(id),
  via_member_id  uuid REFERENCES identity.member(id),
  delivered_at   timestamptz NOT NULL DEFAULT now(),
  read_at        timestamptz,
  forwarded_at   timestamptz,
  reminded_at    timestamptz,
  outbound       text NOT NULL DEFAULT 'pending'
                 CHECK (outbound IN ('pending', 'sent', 'not_configured', 'no_phone', 'failed')),
  PRIMARY KEY (notice_id, member_id)
);
CREATE INDEX IF NOT EXISTS idx_notice_recipient_member ON governance.notice_recipient (member_id, delivered_at DESC);

GRANT SELECT, INSERT ON governance.notice TO identity_app;
GRANT SELECT, INSERT, UPDATE ON governance.notice_recipient TO identity_app;
