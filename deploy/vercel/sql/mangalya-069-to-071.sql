-- Mangalya database updates 069, 070 and 071 for the hosted site, in one paste.
-- Where: Supabase > SQL Editor > New query > paste all of this > Run.
-- Adds columns and functions only; no member data is removed. Safe to run twice.
-- All or nothing: if any line fails, nothing is changed.
-- Copied from modules/MOD03-mangalya/07a-db-implementation/migrations.
BEGIN;
SET LOCAL ROLE mangaly_owner;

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

COMMIT;

-- Every line should say true.
SELECT to_regprocedure('mangaly_home_circle.may_answer_for(uuid,uuid)') IS NOT NULL AS update_069,
       to_regprocedure('mangaly_profile.handled_by(uuid[])') IS NOT NULL            AS update_070,
       to_regprocedure('mangaly_horoscope.placements(uuid[])') IS NOT NULL          AS update_071;
