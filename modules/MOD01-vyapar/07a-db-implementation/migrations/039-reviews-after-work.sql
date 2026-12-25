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
