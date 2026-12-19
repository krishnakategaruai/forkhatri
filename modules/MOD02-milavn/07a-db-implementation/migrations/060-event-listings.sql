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
