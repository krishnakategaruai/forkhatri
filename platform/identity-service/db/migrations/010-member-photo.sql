-- =============================================================================
-- 010 — One small account photo (product owner, 25 Dec 2026)
--
-- Changes the 2026-09-14 rule in 003 in one point: a member may keep one photo on
-- the ForKhatri account, so modules can offer it instead of asking again. A photo
-- added inside a module still belongs to that module; it comes here only when the
-- member leaves "Also use it on my ForKhatri account" ticked.
--
-- Never public: only the signed-in member, or a module holding that member's own
-- live session, can read or change it. Goes with the account (ON DELETE CASCADE
-- from finalize_member_deletion). The runtime role may delete here, and only here,
-- because a member can remove their photo at any time.
--
-- Run as identity_owner. Additive and safe to run again.
-- =============================================================================
CREATE TABLE IF NOT EXISTS identity.member_photo (
  member_id   uuid PRIMARY KEY REFERENCES identity.member(id) ON DELETE CASCADE,
  mime        text NOT NULL CHECK (mime IN ('image/jpeg', 'image/png', 'image/webp')),
  bytes       bytea NOT NULL CHECK (octet_length(bytes) BETWEEN 100 AND 409600),
  -- The module the member shared it from ("vyapar").
  shared_from text NOT NULL,
  updated_at  timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE identity.member_photo IS 'One account photo per member, shared by the member from a module. PII.';
GRANT SELECT, INSERT, UPDATE, DELETE ON identity.member_photo TO identity_app;
