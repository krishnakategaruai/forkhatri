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
