-- [FR74/FR75, owner 2026-12-09] Find a worker nearby and call now, without
-- posting or waiting for a request to be accepted. Additive only.
--
-- 1. listings.direct_calls: the worker's own switch, off by default. While on,
--    a signed-in member looking for this trade nearby may call or WhatsApp the
--    profile's verified number inside the worker's call hours and daily cap.
-- 2. contact_attempts.listing_id: which profile a direct tap was for. It counts
--    towards the caller's daily allowance and the worker's daily cap.
-- Traces to: BR25, FR02, FR24, FR33, FR74, FR75
ALTER TABLE vyapar_listings.listings ADD COLUMN IF NOT EXISTS direct_calls boolean NOT NULL DEFAULT false;
COMMENT ON COLUMN vyapar_listings.listings.direct_calls IS
  '[FR74] Owner lets members nearby call without a request first. Off by default.';
CREATE INDEX IF NOT EXISTS listings_direct_calls_idx ON vyapar_listings.listings (id) WHERE direct_calls;

ALTER TABLE vyapar_enquiries.contact_attempts ADD COLUMN IF NOT EXISTS listing_id uuid;  -- no cross-schema FK
ALTER TABLE vyapar_enquiries.contact_attempts DROP CONSTRAINT IF EXISTS contact_attempts_target_check;
ALTER TABLE vyapar_enquiries.contact_attempts ADD CONSTRAINT contact_attempts_target_check
  CHECK (enquiry_id IS NOT NULL OR opportunity_id IS NOT NULL OR listing_id IS NOT NULL);
CREATE INDEX IF NOT EXISTS contact_attempts_direct_idx
  ON vyapar_enquiries.contact_attempts (caller_id, at DESC) WHERE listing_id IS NOT NULL;
