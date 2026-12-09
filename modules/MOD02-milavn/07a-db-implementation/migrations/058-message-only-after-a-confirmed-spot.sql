-- =============================================================================
-- 058 — Tapping "Interested" no longer lets people message each other.
--       (FUNCTION-CHALLENGES ML-2, 2026-12-09; October critique H1. Claude's
--       recommended option, on the owner's instruction to recommend.)
--
-- WHY: until now anyone who tapped "Interested" on an activity could message every
--   other person who had tapped Interested or Going, and the host. "Interested" is a
--   bookmark, not a commitment, so it opened every attendee's inbox to strangers.
--
-- HOW: can_message() is replaced with the same rule minus "interested": two people may
--   message when they share a circle, or both hold a confirmed spot (going, checked in,
--   attended) in the same occurrence, or one hosts an occurrence the other holds a
--   confirmed spot in. Existing conversations are not deleted; only new ones follow the
--   stricter rule. Group chats of events already use confirmed spots.
-- =============================================================================
CREATE OR REPLACE FUNCTION milavn_connect.can_message(p_a uuid, p_b uuid)
RETURNS boolean LANGUAGE sql SECURITY DEFINER STABLE
SET search_path = milavn_connect, milavn_circle, milavn_activity, milavn_safety, pg_catalog AS $$
  SELECT p_a <> p_b
    AND NOT milavn_safety.is_blocked_either_way(p_a, p_b)
    AND (
      EXISTS (SELECT 1 FROM milavn_circle.circle_membership x JOIN milavn_circle.circle_membership y ON x.circle_id = y.circle_id
              WHERE x.member_id = p_a AND y.member_id = p_b AND x.left_at IS NULL AND y.left_at IS NULL)
      OR EXISTS (SELECT 1 FROM milavn_activity.participation x JOIN milavn_activity.participation y ON x.occurrence_id = y.occurrence_id
                 WHERE x.member_id = p_a AND y.member_id = p_b
                   AND x.status IN ('going','checked_in','attended') AND y.status IN ('going','checked_in','attended'))
      OR EXISTS (SELECT 1 FROM milavn_activity.occurrence o JOIN milavn_activity.participation p ON p.occurrence_id = o.id
                 WHERE ((o.creator_member_id = p_a AND p.member_id = p_b) OR (o.creator_member_id = p_b AND p.member_id = p_a))
                   AND p.status IN ('going','checked_in','attended'))
    );
$$;
GRANT EXECUTE ON FUNCTION milavn_connect.can_message(uuid, uuid) TO milavn_app;
