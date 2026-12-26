-- ForKhatri database updates of December 2026 for the hosted site, in one paste.
-- Where: Supabase > SQL Editor > New query > paste all of this > Run.
-- Adds tables, columns, rules and functions; no member data is removed. Safe to run twice.
-- All or nothing: if any line fails, nothing is changed.
-- Each part is an exact copy of the module's own migration files, run as that module's owner.
-- Left out: Vyapar 037, which only rewrites sample business names.
BEGIN;

-- ############ ForKhatri account ############
SELECT set_config('search_path', '"$user", public', true),
       set_config('role', (SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname = 'identity'), true);

-- ==== platform/identity-service/db/migrations/009-samaj-notices.sql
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

-- ==== platform/identity-service/db/migrations/010-member-photo.sql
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
-- Row rules are on, and only the identity service's own login passes them.
ALTER TABLE identity.member_photo ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS member_photo_service ON identity.member_photo;
CREATE POLICY member_photo_service ON identity.member_photo TO identity_app USING (true) WITH CHECK (true);

-- ############ Mangalya ############
SELECT set_config('search_path', '"$user", public', true),
       set_config('role', (SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname = 'mangaly_profile'), true);

-- ==== modules/MOD03-mangalya/07a-db-implementation/migrations/069-acting-for-the-candidate.sql
-- =============================================================================
-- 069 — A sibling or relative who looks after a candidate's search may send
--       requests for them, once the family says so.
--       (Owner, 2026-12-09, FUNCTION-CHALLENGES M-1: "an elder sibling might be
--       looking over her brother or sister when the parents are not there; in
--       that case they need to send requests, we should not block it". A sibling
--       who CREATES the profile has direct access automatically. Approval goes
--       to the bride or groom; no admin queue.)
--
-- WHY:
--   Until now only a parent or guardian could send a request in the candidate's
--   name (DEC-V1-019, 2026-09-25). A brother who made his sister's profile was a
--   "sibling" and was refused. The role (parent / guardian / sibling / relative)
--   stays what groups the circle; what is added is a per-member status.
--
-- HOW (additive; parents and guardians are untouched):
--   * membership.acting_status: none | requested | granted | declined.
--     acting_source: maker | candidate | family (who gave it).
--   * The person who made a profile and is a sibling or relative starts granted
--     ('maker'). Existing rows are backfilled the same way.
--   * A sibling or relative asks (none/declined -> requested). The candidate, a
--     parent or guardian, or the maker (while the profile is still unclaimed)
--     decides. The candidate, a parent or a guardian may also give or take away
--     the right at any time.
--   * Answering requests stays with the candidate, parents and guardians. The one
--     exception: a profile still run by its maker, with no parent or guardian in
--     the circle, may be answered by that maker.
-- =============================================================================

ALTER TABLE mangaly_home_circle.membership
    ADD COLUMN IF NOT EXISTS acting_status       text NOT NULL DEFAULT 'none',
    ADD COLUMN IF NOT EXISTS acting_source       text,
    ADD COLUMN IF NOT EXISTS acting_requested_at timestamptz,
    ADD COLUMN IF NOT EXISTS acting_decided_by   uuid,
    ADD COLUMN IF NOT EXISTS acting_decided_at   timestamptz;

ALTER TABLE mangaly_home_circle.membership
    DROP CONSTRAINT IF EXISTS membership_acting_status_chk;
ALTER TABLE mangaly_home_circle.membership
    ADD CONSTRAINT membership_acting_status_chk
    CHECK (acting_status IN ('none', 'requested', 'granted', 'declined'));
ALTER TABLE mangaly_home_circle.membership
    DROP CONSTRAINT IF EXISTS membership_acting_source_chk;
ALTER TABLE mangaly_home_circle.membership
    ADD CONSTRAINT membership_acting_source_chk
    CHECK (acting_source IS NULL OR acting_source IN ('maker', 'candidate', 'family'));

-- The person who made the profile already runs it: keep that true.
UPDATE mangaly_home_circle.membership m
   SET acting_status = 'granted', acting_source = 'maker', acting_decided_at = now()
  FROM mangaly_profile.profile p
 WHERE p.account_id = m.candidate_profile_id
   AND p.created_by_account_id = m.member_account_id
   AND m.relationship_type::text IN ('sibling', 'relative')
   AND m.status = 'active'
   AND m.acting_status = 'none';

-- Is `p_member` a parent or guardian in `p_candidate`'s circle?
CREATE OR REPLACE FUNCTION mangaly_home_circle.is_parent_or_guardian(p_member uuid, p_candidate uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_home_circle, pg_temp
AS $$
    SELECT EXISTS (
        SELECT 1 FROM mangaly_home_circle.membership x
         WHERE x.candidate_profile_id = p_candidate
           AND x.member_account_id = p_member
           AND x.status = 'active'
           AND x.relationship_type::text IN ('parent', 'guardian')
    );
$$;
REVOKE ALL ON FUNCTION mangaly_home_circle.is_parent_or_guardian(uuid, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_home_circle.is_parent_or_guardian(uuid, uuid) TO mangaly_app;

-- May `p_decider` give, refuse or take away a sibling's or relative's right to
-- send requests? The candidate, a parent or guardian, or the maker of a profile
-- the candidate has not yet taken over.
CREATE OR REPLACE FUNCTION mangaly_home_circle.may_decide_acting(p_decider uuid, p_candidate uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_home_circle, mangaly_profile, pg_temp
AS $$
    SELECT p_decider = p_candidate
        OR mangaly_home_circle.is_parent_or_guardian(p_decider, p_candidate)
        OR (
            mangaly_profile.can_manage(p_decider, p_candidate)
            AND EXISTS (
                SELECT 1 FROM mangaly_home_circle.membership x
                 WHERE x.candidate_profile_id = p_candidate
                   AND x.member_account_id = p_decider
                   AND x.status = 'active'
                   AND x.acting_status = 'granted'
            )
        );
$$;
REVOKE ALL ON FUNCTION mangaly_home_circle.may_decide_acting(uuid, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_home_circle.may_decide_acting(uuid, uuid) TO mangaly_app;

-- May `p_member` ANSWER a request that comes in for `p_candidate`? A parent or
-- guardian, or - only while the profile is still run by its maker and no parent
-- or guardian is in the circle - that maker. (The candidate answers for
-- themselves; this is about everyone else.)
CREATE OR REPLACE FUNCTION mangaly_home_circle.may_answer_for(p_member uuid, p_candidate uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_home_circle, mangaly_profile, pg_temp
AS $$
    SELECT mangaly_home_circle.is_parent_or_guardian(p_member, p_candidate)
        OR (
            mangaly_profile.can_manage(p_member, p_candidate)
            AND EXISTS (
                SELECT 1 FROM mangaly_home_circle.membership x
                 WHERE x.candidate_profile_id = p_candidate
                   AND x.member_account_id = p_member
                   AND x.status = 'active'
                   AND x.acting_status = 'granted'
            )
            AND NOT EXISTS (
                SELECT 1 FROM mangaly_home_circle.membership y
                 WHERE y.candidate_profile_id = p_candidate
                   AND y.status = 'active'
                   AND y.relationship_type::text IN ('parent', 'guardian')
            )
        );
$$;
REVOKE ALL ON FUNCTION mangaly_home_circle.may_answer_for(uuid, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_home_circle.may_answer_for(uuid, uuid) TO mangaly_app;

-- A sibling or relative asks to look after the search.
CREATE OR REPLACE FUNCTION mangaly_home_circle.ask_to_act(p_member uuid, p_membership uuid)
RETURNS TABLE (candidate_account_id uuid)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = mangaly_home_circle, mangaly_authz, pg_temp
AS $$
BEGIN
    IF NOT mangaly_authz.is_self(p_member) THEN
        RETURN;
    END IF;
    RETURN QUERY
    WITH u AS (
        UPDATE mangaly_home_circle.membership m
           SET acting_status = 'requested', acting_requested_at = now(), updated_at = now()
         WHERE m.id = p_membership
           AND m.member_account_id = p_member
           AND m.status = 'active'
           AND m.relationship_type::text IN ('sibling', 'relative')
           AND m.acting_status IN ('none', 'declined')
        RETURNING m.candidate_profile_id
    )
    SELECT u.candidate_profile_id FROM u;
END;
$$;
REVOKE ALL ON FUNCTION mangaly_home_circle.ask_to_act(uuid, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_home_circle.ask_to_act(uuid, uuid) TO mangaly_app;

-- Decide: p_status is granted (approve, or give unasked), declined (refuse a
-- request) or none (take the right away). Returns the row when it changed.
CREATE OR REPLACE FUNCTION mangaly_home_circle.set_acting(p_decider uuid, p_membership uuid, p_status text)
RETURNS TABLE (candidate_account_id uuid, member_account_id uuid, new_status text)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = mangaly_home_circle, mangaly_authz, pg_temp
AS $$
BEGIN
    IF p_status NOT IN ('granted', 'declined', 'none') OR NOT mangaly_authz.is_self(p_decider) THEN
        RETURN;
    END IF;
    RETURN QUERY
    WITH t AS (
        SELECT x.id, x.candidate_profile_id AS cand, x.member_account_id AS mem, x.acting_status AS cur
          FROM mangaly_home_circle.membership x
         WHERE x.id = p_membership
           AND x.status = 'active'
           AND x.relationship_type::text IN ('sibling', 'relative')
           AND x.member_account_id <> p_decider
    ),
    u AS (
        UPDATE mangaly_home_circle.membership m
           SET acting_status = p_status,
               acting_source = CASE
                   WHEN p_status = 'granted' THEN
                       CASE WHEN p_decider = m.candidate_profile_id THEN 'candidate' ELSE 'family' END
                   ELSE m.acting_source END,
               acting_decided_by = p_decider,
               acting_decided_at = now(),
               updated_at = now()
          FROM t
         WHERE m.id = t.id
           AND mangaly_home_circle.may_decide_acting(p_decider, t.cand)
           AND (
                (p_status = 'granted'  AND t.cur IN ('requested', 'none', 'declined'))
             OR (p_status = 'declined' AND t.cur = 'requested')
             OR (p_status = 'none'     AND t.cur = 'granted')
           )
        RETURNING m.candidate_profile_id, m.member_account_id, m.acting_status
    )
    SELECT u.candidate_profile_id, u.member_account_id, u.acting_status FROM u;
END;
$$;
REVOKE ALL ON FUNCTION mangaly_home_circle.set_acting(uuid, uuid, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_home_circle.set_acting(uuid, uuid, text) TO mangaly_app;

-- Asks waiting for `p_decider`.
CREATE OR REPLACE FUNCTION mangaly_home_circle.list_pending_acting(p_decider uuid)
RETURNS TABLE (
    membership_id uuid,
    candidate_account_id uuid,
    candidate_name text,
    member_account_id uuid,
    member_name text,
    relationship_type text,
    relation text,
    requested_at timestamptz
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_home_circle, mangaly_profile, mangaly_identity, mangaly_authz, pg_temp
AS $$
    SELECT m.id,
           m.candidate_profile_id,
           COALESCE(p.name, ca.display_name),
           m.member_account_id,
           COALESCE(ma.display_name, mp.name),
           m.relationship_type::text,
           m.relation,
           m.acting_requested_at
      FROM mangaly_home_circle.membership m
      LEFT JOIN mangaly_profile.profile p ON p.account_id = m.candidate_profile_id
      LEFT JOIN mangaly_identity.account ca ON ca.id = m.candidate_profile_id
      LEFT JOIN mangaly_identity.account ma ON ma.id = m.member_account_id
      LEFT JOIN mangaly_profile.profile mp ON mp.account_id = m.member_account_id
     WHERE mangaly_authz.is_self(p_decider)
       AND m.status = 'active'
       AND m.acting_status = 'requested'
       AND m.member_account_id <> p_decider
       AND mangaly_home_circle.may_decide_acting(p_decider, m.candidate_profile_id)
     ORDER BY m.acting_requested_at;
$$;
REVOKE ALL ON FUNCTION mangaly_home_circle.list_pending_acting(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_home_circle.list_pending_acting(uuid) TO mangaly_app;

-- The two readers now say each member's acting status. (Same bodies as 040,
-- one extra column at the end.)
DROP FUNCTION IF EXISTS mangaly_home_circle.list_member_contexts(uuid);
CREATE FUNCTION mangaly_home_circle.list_member_contexts(p_member_account_id uuid)
RETURNS TABLE (
    membership_id uuid,
    candidate_account_id uuid,
    candidate_profile_id uuid,
    candidate_name text,
    relationship_type text,
    joined_at timestamptz,
    member_count integer,
    looking_for text,
    primary_photo_ref text,
    relation text,
    acting_status text
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_home_circle, mangaly_profile, mangaly_identity, mangaly_discovery, mangaly_authz, pg_temp
AS $$
    SELECT DISTINCT ON (m.candidate_profile_id)
           m.id,
           m.candidate_profile_id,
           p.id,
           COALESCE(p.name, a.display_name),
           m.relationship_type::text,
           m.joined_at,
           (SELECT count(*)::integer FROM mangaly_home_circle.membership x
             WHERE x.candidate_profile_id = m.candidate_profile_id AND x.status = 'active'),
           (SELECT i.ranking_input_snapshot->>'looking_for'
              FROM mangaly_discovery.discovery_profile_index i
             WHERE i.profile_id = m.candidate_profile_id),
           (SELECT pm.storage_ref FROM mangaly_profile.profile_media pm
             WHERE pm.profile_id = p.id AND pm.is_primary
               AND pm.media_type::text = 'photo' AND pm.upload_status::text = 'complete'
             LIMIT 1),
           m.relation,
           m.acting_status
      FROM mangaly_home_circle.membership m
      LEFT JOIN mangaly_profile.profile p ON p.account_id = m.candidate_profile_id
      LEFT JOIN mangaly_identity.account a ON a.id = m.candidate_profile_id
     WHERE mangaly_authz.is_self(p_member_account_id)
       AND m.member_account_id = p_member_account_id
       AND m.status = 'active'
     ORDER BY m.candidate_profile_id, m.joined_at;
$$;
REVOKE ALL ON FUNCTION mangaly_home_circle.list_member_contexts(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_home_circle.list_member_contexts(uuid) TO mangaly_app;

DROP FUNCTION IF EXISTS mangaly_home_circle.list_circle_members(uuid);
CREATE FUNCTION mangaly_home_circle.list_circle_members(p_candidate_account_id uuid)
RETURNS TABLE (
    membership_id uuid,
    member_account_id uuid,
    member_name text,
    relationship_type text,
    joined_at timestamptz,
    relation text,
    acting_status text
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_home_circle, mangaly_identity, mangaly_profile, mangaly_authz, pg_temp
AS $$
    SELECT m.id,
           m.member_account_id,
           COALESCE(
               a.display_name,
               (SELECT p.name FROM mangaly_profile.profile p WHERE p.account_id = m.member_account_id)
           ),
           m.relationship_type::text,
           m.joined_at,
           m.relation,
           m.acting_status
      FROM mangaly_home_circle.membership m
      LEFT JOIN mangaly_identity.account a ON a.id = m.member_account_id
     WHERE (
               mangaly_authz.is_self(p_candidate_account_id)
               OR mangaly_authz.has_scope(p_candidate_account_id, 'family_info')
           )
       AND m.candidate_profile_id = p_candidate_account_id
       AND m.status = 'active'
     ORDER BY m.joined_at;
$$;
REVOKE ALL ON FUNCTION mangaly_home_circle.list_circle_members(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_home_circle.list_circle_members(uuid) TO mangaly_app;

-- ==== modules/MOD03-mangalya/07a-db-implementation/migrations/070-candidate-says-the-final-yes.sql
-- =============================================================================
-- 070 — The bride or groom says the final yes, and a profile says who handles it.
--       (Owner, 2026-12-25, DEC-V1-038. Replaces "whoever answers first answers
--       for the family", 2026-09-21.)
--
-- WHY:
--   A parent's Accept used to open both families' full profiles and the couple's
--   private chat, even when the son or daughter had not agreed. Parents still
--   find, send, like and refuse matches; a match is made only when BOTH
--   candidates have said yes themselves.
--
-- HOW (additive; accepted connections are untouched):
--   * `target_agreed_at`  — the candidate who was asked said yes themselves.
--   * `subject_agreed_at` — the candidate a family member sent the request FOR
--     said yes themselves. A request the candidate sent is already their yes, so
--     it stays NULL there (acting = subject).
--   * `family_liked_at/by` — a parent, guardian or maker on the asked side likes
--     it. The request stays pending until the candidate answers.
--   * A trigger makes the database the enforcement point: a yes can be written
--     only by the candidate it belongs to, and `pending` cannot become
--     `accepted` without both.
--   * `handled_by()` derives who runs a profile from the facts (who made it,
--     whether the candidate has taken it over, who is in the circle). It is never
--     something a person can choose, and it returns a relation, never a name.
-- Idempotent: safe to re-run.
-- =============================================================================

ALTER TABLE mangaly_connection.connection_request
    ADD COLUMN IF NOT EXISTS subject_agreed_at timestamptz,
    ADD COLUMN IF NOT EXISTS target_agreed_at  timestamptz,
    ADD COLUMN IF NOT EXISTS family_liked_at   timestamptz,
    ADD COLUMN IF NOT EXISTS family_liked_by   uuid;

CREATE OR REPLACE FUNCTION mangaly_connection.guard_candidate_yes()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = mangaly_connection, mangaly_authz, pg_temp
AS $$
BEGIN
    IF NEW.target_agreed_at IS NOT NULL AND NEW.target_agreed_at IS DISTINCT FROM OLD.target_agreed_at
       AND mangaly_authz.is_self(NEW.target_profile_id) IS NOT TRUE THEN
        RAISE EXCEPTION 'only the candidate can say yes for themselves' USING ERRCODE = 'MGL70';
    END IF;
    IF NEW.subject_agreed_at IS NOT NULL AND NEW.subject_agreed_at IS DISTINCT FROM OLD.subject_agreed_at
       AND mangaly_authz.is_self(NEW.subject_account_id) IS NOT TRUE THEN
        RAISE EXCEPTION 'only the candidate can say yes for themselves' USING ERRCODE = 'MGL70';
    END IF;
    IF NEW.status = 'accepted' AND OLD.status <> 'accepted'
       AND (NEW.target_agreed_at IS NULL
            OR (NEW.acting_account_id <> NEW.subject_account_id AND NEW.subject_agreed_at IS NULL)) THEN
        RAISE EXCEPTION 'a match needs a yes from both candidates' USING ERRCODE = 'MGL71';
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS connection_candidate_yes ON mangaly_connection.connection_request;
CREATE TRIGGER connection_candidate_yes
    BEFORE UPDATE ON mangaly_connection.connection_request
    FOR EACH ROW EXECUTE FUNCTION mangaly_connection.guard_candidate_yes();

-- The exact relation of whoever sent the request, and (to the asked side only)
-- who in the family liked it or refused it.
CREATE OR REPLACE FUNCTION mangaly_connection.request_family_info(p_connection_id uuid)
RETURNS TABLE (
    sender_relation text,
    answered_name   text,
    answered_role   text,
    answered_relation text
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_connection, mangaly_home_circle, mangaly_identity, mangaly_authz, pg_temp
AS $$
    WITH cr AS (
        SELECT c.*,
               (mangaly_authz.is_self(c.target_profile_id) IS TRUE
                OR mangaly_authz.has_scope(c.target_profile_id, 'family_info') IS TRUE) AS asked_side,
               -- The candidate's own no is theirs alone: nobody else is named for it.
               CASE WHEN c.status = 'declined'
                    THEN NULLIF(c.decided_by_account_id, c.target_profile_id)
                    ELSE c.family_liked_by END AS answered_by
          FROM mangaly_connection.connection_request c
         WHERE c.id = p_connection_id
    )
    SELECT (SELECT m.relation FROM mangaly_home_circle.membership m
             WHERE m.candidate_profile_id = cr.subject_account_id
               AND m.member_account_id = cr.acting_account_id
             ORDER BY (m.status = 'active') DESC, m.joined_at DESC LIMIT 1),
           CASE WHEN cr.asked_side THEN a.display_name END,
           CASE WHEN cr.asked_side THEN fm.relationship_type::text END,
           CASE WHEN cr.asked_side THEN fm.relation END
      FROM cr
      LEFT JOIN mangaly_identity.account a ON a.id = cr.answered_by
      LEFT JOIN LATERAL (
            SELECT m.relationship_type, m.relation FROM mangaly_home_circle.membership m
             WHERE m.candidate_profile_id = cr.target_profile_id
               AND m.member_account_id = cr.answered_by
             ORDER BY (m.status = 'active') DESC, m.joined_at DESC LIMIT 1) fm ON true
     WHERE cr.asked_side
        OR mangaly_authz.is_self(cr.subject_account_id)
        OR mangaly_authz.is_self(cr.acting_account_id)
        OR mangaly_authz.has_scope(cr.subject_account_id, 'family_info');
$$;
REVOKE ALL ON FUNCTION mangaly_connection.request_family_info(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_connection.request_family_info(uuid) TO mangaly_app;

-- Who handles each profile.
--   self        the candidate, with nobody else acting
--   self_family the candidate, with a parent, guardian or allowed relative helping
--   family      someone made it and the candidate has not taken it over yet; `role`
--               and `relation` are the maker's, or NULL when the maker is not family
CREATE OR REPLACE FUNCTION mangaly_profile.handled_by(p_accounts uuid[])
RETURNS TABLE (account_id uuid, kind text, role text, relation text, gender text)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_profile, mangaly_home_circle, pg_temp
AS $$
    SELECT p.account_id,
           CASE WHEN p.created_by_account_id IS NOT NULL
                     AND p.created_by_account_id <> p.account_id
                     AND p.claimed_at IS NULL THEN 'family'
                WHEN EXISTS (SELECT 1 FROM mangaly_home_circle.membership h
                              WHERE h.candidate_profile_id = p.account_id AND h.status = 'active'
                                AND (h.relationship_type::text IN ('parent', 'guardian')
                                     OR h.acting_status = 'granted')) THEN 'self_family'
                ELSE 'self' END,
           mk.relationship_type::text,
           mk.relation,
           p.gender
      FROM mangaly_profile.profile p
      LEFT JOIN LATERAL (
            SELECT m.relationship_type, m.relation
              FROM mangaly_home_circle.membership m
             WHERE p.claimed_at IS NULL
               AND p.created_by_account_id <> p.account_id
               AND m.candidate_profile_id = p.account_id
               AND m.status = 'active'
               AND (m.member_account_id = p.created_by_account_id
                    OR m.relationship_type::text IN ('parent', 'guardian'))
             ORDER BY (m.member_account_id = p.created_by_account_id) DESC, m.joined_at LIMIT 1) mk ON true
     WHERE p.account_id = ANY(p_accounts)
       AND NULLIF(current_setting('mangaly.account_id', true), '') IS NOT NULL;
$$;
REVOKE ALL ON FUNCTION mangaly_profile.handled_by(uuid[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION mangaly_profile.handled_by(uuid[]) TO mangaly_app;

-- Account deletion (migration 067): a request someone merely liked for their son
-- or daughter stays the two candidates' own, without the deleted person's id.
CREATE OR REPLACE FUNCTION mangaly_connection.forget_family_like()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = mangaly_connection, pg_temp
AS $$
BEGIN
    UPDATE mangaly_connection.connection_request SET family_liked_by = NULL WHERE family_liked_by = OLD.id;
    RETURN OLD;
END;
$$;
REVOKE ALL ON FUNCTION mangaly_connection.forget_family_like() FROM PUBLIC;
DROP TRIGGER IF EXISTS account_forget_family_like ON mangaly_identity.account;
CREATE TRIGGER account_forget_family_like
    AFTER DELETE ON mangaly_identity.account
    FOR EACH ROW EXECUTE FUNCTION mangaly_connection.forget_family_like();

-- ==== modules/MOD03-mangalya/07a-db-implementation/migrations/071-kundli-follows-the-birth-details.sql
-- =============================================================================
-- 071 — The kundli used for matching follows the birth details saved now.
--
-- WHY (owner, 2026-12-25: "Kundali matching is not accurate"):
--   Charts are append-only and "the newest row is current" (056). Two saves
--   broke that, and the match then used a kundli that was not the person's:
--   * a time changed and changed back: the first chart already existed, so no
--     row was added and the wrong one stayed the newest;
--   * a birth place withdrawn, or the calculation unavailable while the time
--     was corrected: the old chart stayed current.
--   `current_since` says when a chart last became the current one, and
--   `withdrawn_at` says it no longer matches the saved details. The chart
--   itself is still never rewritten.
-- AFTER APPLYING: run scripts/recalculate_horoscope_charts.py once, which puts
-- right every chart already left behind.
-- Idempotent: safe to re-run.
-- =============================================================================

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                  WHERE table_schema = 'mangaly_horoscope' AND table_name = 'chart' AND column_name = 'current_since') THEN
    ALTER TABLE mangaly_horoscope.chart ADD COLUMN current_since timestamptz;
    UPDATE mangaly_horoscope.chart SET current_since = created_at;
    ALTER TABLE mangaly_horoscope.chart ALTER COLUMN current_since SET DEFAULT now();
    ALTER TABLE mangaly_horoscope.chart ALTER COLUMN current_since SET NOT NULL;
  END IF;
END $$;
ALTER TABLE mangaly_horoscope.chart ADD COLUMN IF NOT EXISTS withdrawn_at timestamptz;
CREATE INDEX IF NOT EXISTS chart_account_current ON mangaly_horoscope.chart (account_id, current_since DESC)
  WHERE withdrawn_at IS NULL;
-- Only which chart is current may change; row level security keeps it to one's own.
GRANT UPDATE (current_since, withdrawn_at) ON mangaly_horoscope.chart TO mangaly_app;

CREATE OR REPLACE FUNCTION mangaly_horoscope.current_chart(p_account uuid)
RETURNS TABLE (account_id uuid, calculation_id text, rules_version text, chart jsonb, created_at timestamptz, gender text)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_horoscope, mangaly_profile, pg_temp
AS $$
    SELECT c.account_id, c.calculation_id, c.rules_version, c.chart, c.created_at, p.gender::text
      FROM mangaly_horoscope.chart c
      JOIN mangaly_profile.profile p ON p.account_id = c.account_id
     WHERE c.account_id = p_account
       AND c.withdrawn_at IS NULL
       AND mangaly_horoscope.can_read(p_account)
     ORDER BY c.current_since DESC
     LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION mangaly_horoscope.placements(p_accounts uuid[])
RETURNS TABLE (account_id uuid, rashi smallint, nakshatra smallint, moon_sign_half smallint,
               mangal_status text, mangal_level text, rules_version text)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = mangaly_horoscope, mangaly_discovery, pg_temp
AS $$
    SELECT DISTINCT ON (c.account_id)
           c.account_id, c.rashi, c.nakshatra, c.moon_sign_half, c.mangal_status, c.mangal_level, c.rules_version
      FROM mangaly_horoscope.chart c
      JOIN mangaly_discovery.discovery_profile_index i ON i.profile_id = c.account_id AND i.searchable
     WHERE c.account_id = ANY(p_accounts)
       AND c.withdrawn_at IS NULL
       AND NULLIF(current_setting('mangaly.account_id', true), '') IS NOT NULL
     ORDER BY c.account_id, c.current_since DESC;
$$;

-- ############ Milavn ############
SELECT set_config('search_path', '"$user", public', true),
       set_config('role', (SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname = 'milavn_activity'), true);

-- ==== modules/MOD02-milavn/07a-db-implementation/migrations/060-event-listings.sql
-- 060 - "List your event": outside organisers submit events, Samaj reviewers decide (owner, 2026-12-19).
-- Anyone may submit (no Milavn account). A submission waits as 'pending'; a reviewer approves it
-- (it then becomes an ordinary public plan, `occurrence_id`), sends it back with a note, or rejects it.
-- Organiser phone and email are seen by reviewers only. `featured` puts an approved expo or festival
-- in "Main events" on Home and Discover. Idempotent.

CREATE TABLE IF NOT EXISTS milavn_activity.event_listing (
  id               uuid PRIMARY KEY,
  status           text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'returned', 'rejected')),
  title            text NOT NULL CHECK (char_length(title) BETWEEN 3 AND 120),
  event_format     text NOT NULL,
  intent_category  text NOT NULL,
  description      text CHECK (description IS NULL OR char_length(description) <= 2000),
  time_start       timestamptz NOT NULL,
  time_end         timestamptz,
  daily_hours      text CHECK (daily_hours IS NULL OR char_length(daily_hours) <= 80),
  venue_name       text NOT NULL CHECK (char_length(venue_name) BETWEEN 2 AND 160),
  venue_address    text CHECK (venue_address IS NULL OR char_length(venue_address) <= 400),
  locality_city    text NOT NULL,
  locality_zone    text,
  locality_locality text,
  locality_state   text,
  locality_lat     double precision,
  locality_lng     double precision,
  is_free          boolean NOT NULL DEFAULT true,
  price_note       text CHECK (price_note IS NULL OR char_length(price_note) <= 80),
  ticket_url       text CHECK (ticket_url IS NULL OR (ticket_url LIKE 'https://%' AND char_length(ticket_url) <= 500)),
  cover_image_media_id uuid,
  organiser_name   text NOT NULL CHECK (char_length(organiser_name) BETWEEN 2 AND 120),
  organiser_phone  text NOT NULL CHECK (organiser_phone ~ '^\+?[0-9]{10,13}$'),
  organiser_email  text CHECK (organiser_email IS NULL OR char_length(organiser_email) <= 254),
  featured         boolean NOT NULL DEFAULT false,
  review_note      text CHECK (review_note IS NULL OR char_length(review_note) <= 500),
  reviewed_by      uuid,
  reviewed_at      timestamptz,
  occurrence_id    uuid UNIQUE,
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS event_listing_status_idx ON milavn_activity.event_listing (status, created_at DESC);
CREATE INDEX IF NOT EXISTS event_listing_featured_idx ON milavn_activity.event_listing (time_start) WHERE status = 'approved' AND featured;
COMMENT ON TABLE milavn_activity.event_listing IS '[060] Outside events submitted through "List your event"; reviewed by Samaj reviewers (milavn.moderate). Organiser contact is reviewer-only.';

ALTER TABLE milavn_activity.event_listing ENABLE ROW LEVEL SECURITY;
-- Anyone (no member context) may submit, and only as a fresh pending listing.
DROP POLICY IF EXISTS event_listing_submit ON milavn_activity.event_listing;
CREATE POLICY event_listing_submit ON milavn_activity.event_listing
  FOR INSERT WITH CHECK (status = 'pending' AND reviewed_by IS NULL AND occurrence_id IS NULL AND NOT featured);
-- Reviewers read and decide.
DROP POLICY IF EXISTS event_listing_review_read ON milavn_activity.event_listing;
CREATE POLICY event_listing_review_read ON milavn_activity.event_listing
  FOR SELECT USING (current_setting('milavn.permission_scope', true) LIKE '%milavn.moderate%');
DROP POLICY IF EXISTS event_listing_review_write ON milavn_activity.event_listing;
CREATE POLICY event_listing_review_write ON milavn_activity.event_listing
  FOR UPDATE USING (current_setting('milavn.permission_scope', true) LIKE '%milavn.moderate%');

-- What members may see of an approved listing: who listed it, the ticket link and the price note,
-- never the organiser's phone or email. Read through this definer function for any viewer.
CREATE OR REPLACE FUNCTION milavn_activity.listing_public_info(p_occurrence_ids uuid[])
RETURNS TABLE (occurrence_id uuid, organiser_name text, ticket_url text, price_note text, daily_hours text, featured boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = milavn_activity, pg_temp AS $$
  SELECT l.occurrence_id, l.organiser_name, l.ticket_url, l.price_note, l.daily_hours, l.featured
    FROM milavn_activity.event_listing l
   WHERE l.status = 'approved' AND l.occurrence_id = ANY (p_occurrence_ids);
$$;

-- The approved, featured listings still on between two moments (a multi-day expo counts every day).
CREATE OR REPLACE FUNCTION milavn_activity.featured_listing_occurrences(p_from timestamptz, p_to timestamptz)
RETURNS TABLE (occurrence_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = milavn_activity, pg_temp AS $$
  SELECT l.occurrence_id
    FROM milavn_activity.event_listing l
   WHERE l.status = 'approved' AND l.featured AND l.occurrence_id IS NOT NULL
     AND l.time_start < p_to AND coalesce(l.time_end, l.time_start + interval '3 hours') > p_from
   ORDER BY l.time_start;
$$;

-- Spam guard for the public form: submissions from one phone in the last day.
CREATE OR REPLACE FUNCTION milavn_activity.listing_count_for_phone(p_phone text, p_since timestamptz)
RETURNS integer
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = milavn_activity, pg_temp AS $$
  SELECT count(*)::int FROM milavn_activity.event_listing WHERE organiser_phone = p_phone AND created_at >= p_since;
$$;

GRANT SELECT, INSERT, UPDATE ON milavn_activity.event_listing TO milavn_app;
REVOKE ALL ON FUNCTION milavn_activity.listing_public_info(uuid[]) FROM PUBLIC;
REVOKE ALL ON FUNCTION milavn_activity.featured_listing_occurrences(timestamptz, timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION milavn_activity.listing_count_for_phone(text, timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION milavn_activity.listing_public_info(uuid[]) TO milavn_app;
GRANT EXECUTE ON FUNCTION milavn_activity.featured_listing_occurrences(timestamptz, timestamptz) TO milavn_app;
GRANT EXECUTE ON FUNCTION milavn_activity.listing_count_for_phone(text, timestamptz) TO milavn_app;

-- Approved expos (big fairs with many stalls) still on between two moments, featured or not: Home's "Expos to explore".
CREATE OR REPLACE FUNCTION milavn_activity.expo_listing_occurrences(p_from timestamptz, p_to timestamptz)
RETURNS TABLE (occurrence_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = milavn_activity, pg_temp AS $$
  SELECT l.occurrence_id
    FROM milavn_activity.event_listing l
   WHERE l.status = 'approved' AND l.event_format = 'expo' AND l.occurrence_id IS NOT NULL
     AND l.time_start < p_to AND coalesce(l.time_end, l.time_start + interval '3 hours') > p_from
   ORDER BY l.featured DESC, l.time_start;
$$;
REVOKE ALL ON FUNCTION milavn_activity.expo_listing_occurrences(timestamptz, timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION milavn_activity.expo_listing_occurrences(timestamptz, timestamptz) TO milavn_app;

-- ############ Vyapar ############
SELECT set_config('search_path', '"$user", public', true),
       set_config('role', (SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname = 'vyapar_identity'), true);

-- ==== modules/MOD01-vyapar/07a-db-implementation/migrations/038-member-photo.sql
-- 038: a member's own photo (24 Dec 2026). One small picture per member, kept
-- in the database so it survives a redeploy (a serverless host has no disk of
-- its own). `id` is the public, unguessable address and changes with every new
-- photo, so an old address stops working at once; listings.image_url holds
-- "/v1/photos/<id>". Goes with the member (erase_member deletes the member row).
-- Additive and safe to run again.
CREATE TABLE IF NOT EXISTS vyapar_identity.member_photos (
  member_id  text PRIMARY KEY REFERENCES vyapar_identity.members(id) ON DELETE CASCADE,
  id         uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
  mime       text NOT NULL CHECK (mime IN ('image/jpeg', 'image/png', 'image/webp')),
  bytes      bytea NOT NULL CHECK (octet_length(bytes) BETWEEN 100 AND 409600),
  created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE vyapar_identity.member_photos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS member_photos_read ON vyapar_identity.member_photos;
CREATE POLICY member_photos_read ON vyapar_identity.member_photos FOR SELECT USING (true);
DROP POLICY IF EXISTS member_photos_own ON vyapar_identity.member_photos;
CREATE POLICY member_photos_own ON vyapar_identity.member_photos
  USING (member_id = current_setting('vyapar.authz_context', true))
  WITH CHECK (member_id = current_setting('vyapar.authz_context', true));
GRANT SELECT, INSERT, UPDATE, DELETE ON vyapar_identity.member_photos TO vyapar_app;

-- ==== modules/MOD01-vyapar/07a-db-implementation/migrations/039-reviews-after-work.sql
-- 039: reviews after the work ends (25 Dec 2026).
--  * A review now says which side the person was on: they did the work ('worker'),
--    they hired ('hirer'), or a partnership ('partner'). Found with it: a review
--    earned through a job or project post had no profile to stand on and was shown
--    nowhere. It now stands on the person's one live profile.
--  * "Would you hire them" counts leave out reviews about them as a hirer; those are
--    counted on their own, for the people thinking of working for them.
--  * The person reviewed may answer once, in public.
--  * One reminder in the last week of the 30 days.
-- Additive and safe to run again.
ALTER TABLE vyapar_reviews.review_invites ADD COLUMN IF NOT EXISTS subject_role text CHECK (subject_role IN ('worker','hirer','partner'));
ALTER TABLE vyapar_reviews.review_invites ADD COLUMN IF NOT EXISTS reminded_at timestamptz;
ALTER TABLE vyapar_reviews.reviews ADD COLUMN IF NOT EXISTS subject_role text CHECK (subject_role IN ('worker','hirer','partner'));
ALTER TABLE vyapar_reviews.reviews ADD COLUMN IF NOT EXISTS reply text CHECK (reply IS NULL OR char_length(reply) BETWEEN 2 AND 500);
ALTER TABLE vyapar_reviews.reviews ADD COLUMN IF NOT EXISTS replied_at timestamptz;

-- Which side was this person on? A completed contract says it outright. Without one:
-- who answers a post is offering to work, who writes to a profile wants to hire.
CREATE OR REPLACE FUNCTION vyapar_reviews.role_in(p_kind text, p_id uuid, p_member text)
RETURNS text LANGUAGE sql STABLE SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
  SELECT CASE WHEN p_kind <> 'enquiry' THEN 'partner' ELSE coalesce(
    (SELECT CASE WHEN c.client_member_id = p_member THEN 'hirer' ELSE 'worker' END
       FROM vyapar_contracts.contracts c WHERE c.enquiry_id = p_id AND c.state = 'completed' ORDER BY c.completed_at DESC LIMIT 1),
    (SELECT CASE WHEN o.type IN ('partnership','community') THEN 'partner'
                 WHEN (e.opportunity_id IS NOT NULL) = (e.provider_id = p_member) THEN 'hirer' ELSE 'worker' END
       FROM vyapar_enquiries.enquiries e LEFT JOIN vyapar_opportunities.opportunities o ON o.id = e.opportunity_id WHERE e.id = p_id),
    'partner') END;
$$;
REVOKE ALL ON FUNCTION vyapar_reviews.role_in(text, uuid, text) FROM PUBLIC;

UPDATE vyapar_reviews.review_invites SET subject_role = vyapar_reviews.role_in(interaction_kind, interaction_id, subject_member_id) WHERE subject_role IS NULL;
UPDATE vyapar_reviews.reviews SET subject_role = vyapar_reviews.role_in(interaction_kind, interaction_id, subject_member_id) WHERE subject_role IS NULL;

-- However an invite or review is written, the side is worked out here, never sent in.
CREATE OR REPLACE FUNCTION vyapar_reviews.set_subject_role() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
BEGIN
  NEW.subject_role := vyapar_reviews.role_in(NEW.interaction_kind, NEW.interaction_id, NEW.subject_member_id);
  RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS review_invites_role ON vyapar_reviews.review_invites;
CREATE TRIGGER review_invites_role BEFORE INSERT ON vyapar_reviews.review_invites FOR EACH ROW EXECUTE FUNCTION vyapar_reviews.set_subject_role();
DROP TRIGGER IF EXISTS reviews_role ON vyapar_reviews.reviews;
CREATE TRIGGER reviews_role BEFORE INSERT ON vyapar_reviews.reviews FOR EACH ROW EXECUTE FUNCTION vyapar_reviews.set_subject_role();

-- A listing's reviews: those written about it, and those earned through a post by
-- the person whose one live profile it is.
CREATE OR REPLACE FUNCTION vyapar_reviews.rows_for_listings(p_ids uuid[])
RETURNS TABLE(listing_id uuid, review_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
  SELECT r.subject_listing_id, r.id FROM vyapar_reviews.reviews r WHERE r.subject_listing_id = ANY (p_ids)
  UNION ALL
  SELECT l.id, r.id
    FROM vyapar_listings.listings l
    JOIN vyapar_reviews.reviews r ON r.subject_member_id = l.owner_id AND r.subject_listing_id IS NULL
   WHERE l.id = ANY (p_ids) AND l.state IN ('active_unverified','active_verified');
$$;
REVOKE ALL ON FUNCTION vyapar_reviews.rows_for_listings(uuid[]) FROM PUBLIC;

CREATE OR REPLACE FUNCTION vyapar_reviews.reputation_for_listings(p_ids uuid[])
RETURNS TABLE(listing_id uuid, interactions int, recommends int, top_tags text[], under_review int)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
  WITH visible AS (
    SELECT x.listing_id AS lid, r.state, r.recommend, r.tags
      FROM vyapar_reviews.rows_for_listings(p_ids) x JOIN vyapar_reviews.reviews r ON r.id = x.review_id
     WHERE coalesce(r.subject_role, 'worker') <> 'hirer'
       AND vyapar_reviews.is_revealed(r.interaction_kind, r.interaction_id, r.subject_member_id)
  )
  SELECT l.id,
         (SELECT count(*) FROM visible v WHERE v.lid = l.id AND v.state = 'published')::int,
         (SELECT count(*) FROM visible v WHERE v.lid = l.id AND v.state = 'published' AND v.recommend)::int,
         ARRAY(SELECT t FROM visible v, unnest(v.tags) t WHERE v.lid = l.id AND v.state = 'published'
                GROUP BY t ORDER BY count(*) DESC, t LIMIT 3),
         (SELECT count(*) FROM visible v WHERE v.lid = l.id AND v.state = 'disputed')::int
    FROM unnest(p_ids) AS l(id);
$$;

-- "People who worked for them": counts only.
CREATE OR REPLACE FUNCTION vyapar_reviews.hirer_reputation(p_member text)
RETURNS TABLE(reviews int, recommends int)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
  SELECT count(*)::int, (count(*) FILTER (WHERE r.recommend))::int FROM vyapar_reviews.reviews r
   WHERE r.subject_member_id = p_member AND r.subject_role = 'hirer' AND r.state = 'published'
     AND vyapar_reviews.is_revealed(r.interaction_kind, r.interaction_id, r.subject_member_id);
$$;

DROP FUNCTION IF EXISTS vyapar_reviews.reviews_for_listing(uuid);
CREATE FUNCTION vyapar_reviews.reviews_for_listing(p_listing_id uuid)
RETURNS TABLE(id uuid, recommend boolean, tags text[], comment text, created_at timestamptz, state text,
              author_first_name text, is_subject boolean, is_author boolean, disputed boolean,
              subject_role text, reply text, replied_at timestamptz, work_title text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
  SELECT r.id, r.recommend, r.tags, r.comment, r.created_at, r.state,
         CASE WHEN m.anonymized THEN NULL ELSE split_part(m.display_name, ' ', 1) END,
         r.subject_member_id = current_setting('vyapar.authz_context', true),
         r.author_id = current_setting('vyapar.authz_context', true),
         EXISTS (SELECT 1 FROM vyapar_reviews.review_disputes d WHERE d.review_id = r.id),
         r.subject_role, r.reply, r.replied_at,
         -- a post was public already; a private request's subject is not repeated here
         (SELECT o.title FROM vyapar_enquiries.enquiries e JOIN vyapar_opportunities.opportunities o ON o.id = e.opportunity_id
           WHERE r.interaction_kind = 'enquiry' AND e.id = r.interaction_id AND o.state <> 'removed')
    FROM vyapar_reviews.rows_for_listings(ARRAY[p_listing_id]) x
    JOIN vyapar_reviews.reviews r ON r.id = x.review_id
    LEFT JOIN vyapar_identity.members m ON m.id = r.author_id
   WHERE (r.state = 'published' AND vyapar_reviews.is_revealed(r.interaction_kind, r.interaction_id, r.subject_member_id))
      OR (r.state = 'disputed' AND r.subject_member_id = current_setting('vyapar.authz_context', true))
      OR (r.author_id = current_setting('vyapar.authz_context', true) AND r.state IN ('published','disputed','hidden'))
   ORDER BY r.created_at DESC
   LIMIT 60;
$$;

-- The other side of one finished piece of work, for the person asked to review.
-- `they_reviewed` is a yes/no only: what they wrote stays hidden until is_revealed().
CREATE OR REPLACE FUNCTION vyapar_reviews.review_context(p_kind text, p_id uuid)
RETURNS TABLE(subject_name text, they_reviewed boolean, revealed boolean, their_recommend boolean, their_tags text[], their_comment text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
  SELECT CASE WHEN m.anonymized THEN NULL ELSE split_part(m.display_name, ' ', 1) END,
         t.id IS NOT NULL, v.open, CASE WHEN v.open THEN t.recommend END, CASE WHEN v.open THEN t.tags END, CASE WHEN v.open THEN t.comment END
    FROM vyapar_reviews.review_invites i
    LEFT JOIN vyapar_identity.members m ON m.id = i.subject_member_id
    LEFT JOIN vyapar_reviews.reviews t ON t.interaction_kind = i.interaction_kind AND t.interaction_id = i.interaction_id
                                      AND t.author_id = i.subject_member_id AND t.state = 'published'
    CROSS JOIN LATERAL (SELECT vyapar_reviews.is_revealed(i.interaction_kind, i.interaction_id, i.member_id) AS open) v
   WHERE i.interaction_kind = p_kind AND i.interaction_id = p_id AND i.member_id = current_setting('vyapar.authz_context', true);
$$;

-- One public answer, by the person the review is about, once they can see it.
CREATE OR REPLACE FUNCTION vyapar_reviews.reply_to_review(p_review_id uuid, p_reply text)
RETURNS TABLE(author_id text, interaction_kind text, interaction_id uuid)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
#variable_conflict use_column
DECLARE r vyapar_reviews.reviews%ROWTYPE;
BEGIN
  SELECT * INTO r FROM vyapar_reviews.reviews WHERE id = p_review_id FOR UPDATE;
  IF NOT FOUND OR r.subject_member_id IS DISTINCT FROM current_setting('vyapar.authz_context', true)
     OR r.state <> 'published' OR NOT vyapar_reviews.is_revealed(r.interaction_kind, r.interaction_id, r.subject_member_id) THEN
    RAISE EXCEPTION 'not_subject';
  END IF;
  IF r.reply IS NOT NULL THEN RAISE EXCEPTION 'already_replied'; END IF;
  UPDATE vyapar_reviews.reviews SET reply = p_reply, replied_at = now() WHERE id = p_review_id;
  RETURN QUERY SELECT r.author_id, r.interaction_kind, r.interaction_id;
END $$;

-- The hourly pass only: who has an open invite in its last week, asked once.
CREATE OR REPLACE FUNCTION vyapar_reviews.take_review_reminders(p_limit int DEFAULT 200)
RETURNS TABLE(member_id text, interaction_kind text, interaction_id uuid)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = vyapar_reviews, pg_temp AS $$
#variable_conflict use_column
BEGIN
  IF coalesce(current_setting('vyapar.service_role', true), '') <> 'dispatcher' THEN RAISE EXCEPTION 'dispatcher_only'; END IF;
  RETURN QUERY
  UPDATE vyapar_reviews.review_invites i SET reminded_at = now()
   WHERE i.id IN (SELECT x.id FROM vyapar_reviews.review_invites x
                   WHERE x.used_at IS NULL AND x.reminded_at IS NULL AND x.expires_at > now() AND x.expires_at < now() + interval '7 days'
                     AND NOT EXISTS (SELECT 1 FROM vyapar_reviews.reviews r WHERE r.interaction_kind = x.interaction_kind AND r.interaction_id = x.interaction_id AND r.author_id = x.member_id)
                   ORDER BY x.expires_at LIMIT p_limit FOR UPDATE SKIP LOCKED)
  RETURNING i.member_id, i.interaction_kind, i.interaction_id;
END $$;

REVOKE ALL ON FUNCTION vyapar_reviews.hirer_reputation(text), vyapar_reviews.reviews_for_listing(uuid), vyapar_reviews.review_context(text, uuid),
  vyapar_reviews.reply_to_review(uuid, text), vyapar_reviews.take_review_reminders(int) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION vyapar_reviews.hirer_reputation(text), vyapar_reviews.reviews_for_listing(uuid), vyapar_reviews.review_context(text, uuid),
  vyapar_reviews.reply_to_review(uuid, text), vyapar_reviews.take_review_reminders(int) TO vyapar_app;

-- ############ Counsel ############
SELECT set_config('search_path', '"$user", public', true),
       set_config('role', (SELECT nspowner::regrole::text FROM pg_namespace WHERE nspname = 'counsel'), true);

-- ==== modules/MOD04-counsel/counsel-service/db/migrations/013-money-attendance-unread.sql
-- Trust and money hardening (critique C4 / C5, gaps G-03 / G-04), plus unread counts (T18).
SET LOCAL search_path TO counsel, public;

-- A payout the gateway has accepted but not confirmed is "processing": never shown as paid
-- until the provider says so, and put back to "eligible" if it fails.
ALTER TABLE booking  DROP CONSTRAINT IF EXISTS booking_payout_status_check;
ALTER TABLE booking  ADD  CONSTRAINT booking_payout_status_check  CHECK (payout_status IN ('none','eligible','processing','paid'));
ALTER TABLE purchase DROP CONSTRAINT IF EXISTS purchase_payout_status_check;
ALTER TABLE purchase ADD  CONSTRAINT purchase_payout_status_check CHECK (payout_status IN ('none','eligible','processing','paid'));
ALTER TABLE purchase ADD COLUMN IF NOT EXISTS payout_id uuid;

-- opened_by NULL: opened by Counsel itself, because nothing shows the consultation took place.
ALTER TABLE dispute ALTER COLUMN opened_by DROP NOT NULL;

-- Two reviews of the same thing at once must not both be open.
CREATE UNIQUE INDEX IF NOT EXISTS dispute_one_open_uidx ON dispute(booking_id) WHERE status = 'open';

-- How far each person has read a booking's conversation.
CREATE TABLE IF NOT EXISTS message_read (
  booking_id      uuid NOT NULL REFERENCES booking(id) ON DELETE CASCADE,
  member_id       uuid NOT NULL,
  last_message_id bigint NOT NULL DEFAULT 0,
  PRIMARY KEY (booking_id, member_id)
);

CREATE INDEX IF NOT EXISTS session_event_booking_idx ON session_event(booking_id, at);
CREATE INDEX IF NOT EXISTS payment_ref_idx  ON payment(external_ref);
CREATE INDEX IF NOT EXISTS purchase_ref_idx ON purchase(external_ref);
CREATE INDEX IF NOT EXISTS payout_ref_idx   ON payout(external_ref);
CREATE INDEX IF NOT EXISTS booking_live_idx ON booking(status, starts_at) WHERE status IN ('pending_payment','confirmed','in_progress');

GRANT SELECT, INSERT, UPDATE, DELETE ON message_read TO counsel_app;

-- ==== modules/MOD04-counsel/counsel-service/db/migrations/014-reschedule.sql
-- Moving a booking instead of cancelling it (T17).
SET LOCAL search_path TO counsel, public;

-- The client may move a booking once, free. moved_at says it has been used, moved_from is the time it had.
ALTER TABLE booking ADD COLUMN IF NOT EXISTS moved_at   timestamptz;
ALTER TABLE booking ADD COLUMN IF NOT EXISTS moved_from timestamptz;
-- What cancelling would have returned at the moment it was moved. A later cancellation never returns
-- more, so moving a booking and then cancelling it is not a way around the late charge.
ALTER TABLE booking ADD COLUMN IF NOT EXISTS refund_cap_percent int CHECK (refund_cap_percent BETWEEN 0 AND 100);

COMMIT;

-- Every column should say true.
SELECT to_regclass('governance.notice_recipient') IS NOT NULL AS account_009,
       to_regclass('identity.member_photo') IS NOT NULL AS account_010,
       to_regprocedure('mangaly_home_circle.may_answer_for(uuid,uuid)') IS NOT NULL AS mangalya_069,
       to_regprocedure('mangaly_profile.handled_by(uuid[])') IS NOT NULL AS mangalya_070,
       to_regprocedure('mangaly_horoscope.placements(uuid[])') IS NOT NULL AS mangalya_071,
       to_regclass('milavn_activity.event_listing') IS NOT NULL AS milavn_060,
       to_regclass('vyapar_identity.member_photos') IS NOT NULL AS vyapar_038,
       to_regprocedure('vyapar_reviews.hirer_reputation(text)') IS NOT NULL AS vyapar_039,
       to_regclass('counsel.message_read') IS NOT NULL AS counsel_013,
       EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'counsel' AND table_name = 'booking' AND column_name = 'moved_at') AS counsel_014;
