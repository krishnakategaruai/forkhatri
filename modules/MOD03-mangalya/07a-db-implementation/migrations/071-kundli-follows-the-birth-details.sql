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
