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
