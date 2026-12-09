-- =============================================================================
-- LetsConnect (MOD01) — Postgres schema DDL
-- Snapshot of the current schema, equivalent to applying migrations/001-initial.sql.
-- Keep this file and migrations/ in sync — this file exists for fast local/dev
-- setup (init.sh runs it directly); migrations/ is the authoritative, ordered
-- history. See 07a-db-implementation/README.md.
--
-- Traces to: modules/MOD01-letsconnect/07a-er-model.md (full traceability table),
-- 07-tech-reqs.md (TR001-TR055 + "Closing note for Step 7a"),
-- /MODULE-ARCHITECTURE-STANDARD.md §4/§4b/§4c/§5/§5b/§6.
--
-- Design conventions applied uniformly (see 07a-er-model.md "Assumptions" for
-- the full reasoning on each):
--   1. One Postgres schema per schema-owning component (07-tech-reqs.md
--      "Component decomposition (LetsConnect)" table), plus one infrastructure
--      schema (letsconnect_platform: idempotency + rate-limiting, per
--      MODULE-ARCHITECTURE-STANDARD §4b/§4c) that is not a business-logic
--      component and does not extend the 13-component list. Discovery &
--      Ranking and the Authorization Engine own no tables (logic-only,
--      per 07-tech-reqs.md's own component table) and therefore have no
--      schema of their own — this is a stated decision, not an omission.
--   2. Every table has id (uuid or platform-opaque text pk per 07a-er-model.md),
--      created_at, updated_at (except pure append-only event/log tables, which
--      have created_at/occurred_at only — an update would violate their
--      append-only intent).
--   3. Cross-schema references are stored as plain, indexed columns with NO
--      database-level FOREIGN KEY constraint — a real FK would require
--      granting cross-schema SELECT and would let one component's schema
--      silently depend on another's internal row lifecycle, which is exactly
--      what "no cross-schema join written by any component other than the
--      schema's own owner" (MODULE-ARCHITECTURE-STANDARD §4) forbids.
--      Referential integrity across schemas is enforced by the owning
--      component's own interface at the application layer, not the DB.
--      Within one schema (same owning component), real FK constraints with
--      an explicit cascade rule are used.
--   4. RLS: every table whose rows are visible to more than one actor, or
--      whose sensitivity warrants it, gets RLS enabled at creation time
--      (never bolted on later) per MODULE-ARCHITECTURE-STANDARD §4. The
--      runtime role (letsconnect_app) is a NON-OWNING role — letsconnect_owner (the
--      migration role) owns every object. RLS keys off ONE SET LOCAL session
--      variable the Identity Bridge sets per-transaction (TR050's own exact
--      wording), never plain SET (the pooling-safety failure mode):
--        letsconnect.authz_context  — the platform member id TR050's resolve()
--                                 call produces, bound once per request.
--      A shared helper, letsconnect_identity.is_operator(permission), centralizes
--      the operator-bypass predicate so no table re-derives it independently
--      — it reads the SAME operator_permissions array TR047/TR048/TR049
--      already gate specific admin routes on, so DB-layer and route-layer
--      authorization cannot silently diverge.
--      A second variable, letsconnect.service_role, gates the background
--      dispatcher's read of outbox_event tables (never set by request-time
--      code).
--   5. Outbox pattern (MODULE-ARCHITECTURE-STANDARD §6): the three schemas
--      07-tech-reqs.md names as actually publishing domain events
--      (letsconnect_listings — TR002/TR003/TR048; letsconnect_opportunities — TR013;
--      letsconnect_commercial — TR030) each get their own outbox_event table so
--      the event insert commits in the exact same transaction as the state
--      change it describes. No other schema is given one — inventing an
--      outbox table for a component with no cited domain-event requirement
--      would be an orphan ER element (Pass 2).
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 0. Extensions. Roles are NOT created here.
-- -----------------------------------------------------------------------------
-- Postgres roles are cluster-wide, not database-local, and creating one
-- requires CREATEROLE/superuser — a migration running as the non-superuser
-- letsconnect_owner role cannot create roles, by design (same finding Mangaly's
-- 07a pass made live). Role provisioning is therefore an infrastructure/ops
-- step init.sh performs BEFORE running this file, as an actual admin
-- connection — see init.sh Step 2. This file only assumes letsconnect_owner and
-- letsconnect_app already exist and grants privileges to them; it never attempts
-- CREATE ROLE.
CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- gen_random_uuid()

-- =============================================================================
-- 1. letsconnect_identity — Identity Bridge [TR050, FR44, FR50]
-- Thin per architecture (no credentials, no sessions — those are the
-- platform's own, per MODULE-ARCHITECTURE-STANDARD §5b) but genuinely owns
-- one table: the member-link row every other schema references by plain id.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_identity AUTHORIZATION letsconnect_owner;

-- [TR050/FR50] member.id is the platform's own opaque member id (never a
-- LetsConnect-generated identity) — created just-in-time on first entry via
-- ensure_member() below, never via a signup form. [TR044/FR44] first_run_*
-- track the five-screen progressive first-run (no auth screen in this flow —
-- a structural absence, see TR044). [TR037] deleted_at/anonymized implement
-- the anonymize-in-place deletion contract: on account deletion, this row is
-- scrubbed and anonymized=true is set, but the row (and its id) is NEVER
-- removed, so every other schema's plain member_id/owner_id/sender_id columns
-- continue to resolve — a counterpart's enquiry thread or review is never
-- corrupted by cascade delete (TR037's own explicit rule; IA037).
CREATE TABLE IF NOT EXISTS letsconnect_identity.members (
  id                    text PRIMARY KEY,
  display_name          text NOT NULL,
  phone                 text,
  trust_level           smallint NOT NULL DEFAULT 1,
  language              text NOT NULL DEFAULT 'en' CHECK (language IN ('en','hi','te')),
  locality              text,
  lat                   double precision,
  lng                   double precision,
  radius_km             smallint NOT NULL DEFAULT 10,
  work_mode             text CHECK (work_mode IN ('on_site','remote','both')),
  help_with             text[] NOT NULL DEFAULT '{}',
  capabilities          text[] NOT NULL DEFAULT '{}',
  is_operator           boolean NOT NULL DEFAULT false,
  operator_permissions  text[] NOT NULL DEFAULT '{}' CHECK (operator_permissions <@ ARRAY['verification','content','commercial','analytics','moderation']),
  first_run_done        boolean NOT NULL DEFAULT false,
  first_run_step        smallint NOT NULL DEFAULT 0,
  avatar_url            text,
  anonymized            boolean NOT NULL DEFAULT false,
  deleted_at            timestamptz,
  synced_at             timestamptz NOT NULL DEFAULT now(),
  created_at            timestamptz NOT NULL DEFAULT now(),
  updated_at            timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE letsconnect_identity.members IS
  '[TR050] Thin Identity Bridge member-link row, keyed by the platform member id. PII (phone, locality, lat/lng). Never a login/credential table.';

-- [Cross-cutting §3 / MODULE-ARCHITECTURE-STANDARD §4] shared operator-bypass
-- predicate — every other schema's RLS policies call this instead of
-- re-deriving "is this actor staff with permission X" independently. Reads
-- the SAME operator_permissions array TR047/048/049 already gate admin
-- routes on. SECURITY DEFINER + pinned search_path (search-path injection
-- defense), STABLE (safe to call once per row-check).
CREATE OR REPLACE FUNCTION letsconnect_identity.is_operator(p_permission text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = letsconnect_identity, pg_temp
AS $$
  SELECT EXISTS (
    SELECT 1 FROM letsconnect_identity.members m
    WHERE m.id = current_setting('letsconnect.authz_context', true)
      AND m.is_operator
      AND (p_permission IS NULL OR p_permission = ANY (m.operator_permissions))
  );
$$;
COMMENT ON FUNCTION letsconnect_identity.is_operator(text) IS
  '[MODULE-ARCHITECTURE-STANDARD §4/§5] Shared RLS operator-bypass helper. p_permission NULL means "any operator flag", matching the broad admin-visibility surfaces (e.g. members lookups); a specific permission string (verification|content|commercial|analytics|moderation) matches TR047-TR049''s own route-level gate exactly, so DB and route enforcement cannot silently diverge.';

-- [TR050] Pre-authorization escape hatch, same pattern as Mangaly's
-- lookup_by_identifier(): the row this statement creates/updates is the
-- very row letsconnect.authz_context will reference, so it must run BEFORE that
-- session variable is meaningful for THIS member. Called once per request
-- by the Identity Bridge immediately after it has already independently
-- validated the platform session (TR050) — p_member_id is therefore
-- trusted input from that resolve() call, never raw end-user input.
CREATE OR REPLACE FUNCTION letsconnect_identity.ensure_member(
  p_member_id text, p_display_name text, p_phone text, p_language text
) RETURNS void
LANGUAGE sql SECURITY DEFINER
SET search_path = letsconnect_identity, pg_temp
AS $$
  INSERT INTO letsconnect_identity.members (id, display_name, phone, language)
  VALUES (p_member_id, p_display_name, p_phone, coalesce(p_language, 'en'))
  ON CONFLICT (id) DO UPDATE SET synced_at = now(), updated_at = now();
$$;
COMMENT ON FUNCTION letsconnect_identity.ensure_member(text, text, text, text) IS
  '[TR050/IA050] Idempotent just-in-time upsert, closing the duplicate-row risk. The ONLY write path to this table that runs before letsconnect.authz_context exists for a new member.';

-- [TR034] Narrow, exact-match phone lookup for Business Workspace invites —
-- returns only what the invite flow needs (id, display_name), never a full
-- profile scan, and is the sole path that reads another member's row by a
-- value other than their own id.
CREATE OR REPLACE FUNCTION letsconnect_identity.lookup_member_by_phone(p_phone text)
RETURNS TABLE(id text, display_name text)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = letsconnect_identity, pg_temp
AS $$
  SELECT m.id, m.display_name FROM letsconnect_identity.members m WHERE m.phone = p_phone;
$$;
COMMENT ON FUNCTION letsconnect_identity.lookup_member_by_phone(text) IS '[TR034] Workspace invite-by-phone resolution — narrow response shape by design.';

ALTER TABLE letsconnect_identity.members ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS members_self_or_operator ON letsconnect_identity.members;
CREATE POLICY members_self_or_operator ON letsconnect_identity.members
  USING (id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL))
  WITH CHECK (id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL));

GRANT USAGE ON SCHEMA letsconnect_identity TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA letsconnect_identity TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_identity.is_operator(text) TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_identity.ensure_member(text, text, text, text) TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_identity.lookup_member_by_phone(text) TO letsconnect_app;

-- =============================================================================
-- 2. letsconnect_listings — Listings & Verification [FR01-FR10, FR47]
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_listings AUTHORIZATION letsconnect_owner;

-- [FR01, FR04, FR48] shared reference list; free-text fallback via
-- unmapped_labels[]/aliases[] (CCR10) so nothing is ever blocked pending
-- taxonomy review.
CREATE TABLE IF NOT EXISTS letsconnect_listings.taxonomy_terms (
  id          serial PRIMARY KEY,
  kind        text NOT NULL CHECK (kind IN ('category','capability')),
  slug        text NOT NULL,
  name_en     text NOT NULL,
  name_hi     text,
  name_te     text,
  icon        text,
  parent_id   int REFERENCES letsconnect_listings.taxonomy_terms(id),
  aliases     text[] NOT NULL DEFAULT '{}',
  status      text NOT NULL DEFAULT 'active' CHECK (status IN ('active','unmapped','merged')),
  merged_into int REFERENCES letsconnect_listings.taxonomy_terms(id),
  -- [018] one-line plain-language description per language; parent_id (above)
  -- is filled for every capability (category -> capability tree).
  description_en text,
  description_hi text,
  description_te text,
  version     int NOT NULL DEFAULT 1,
  created_at  timestamptz NOT NULL DEFAULT now(),
  updated_at  timestamptz NOT NULL DEFAULT now(),
  UNIQUE (kind, slug)
);

-- [FR01-FR07, FR10, FR16, FR30, FR42] BusinessProfile | ProfessionalListingProfile.
-- setup_step [TR004 gap] makes "reached Discover before optional fields" a
-- server-verifiable state. intent_visible defaults false [FR05 — private by
-- default]; capability_visible is an INDEPENDENT boolean — the two must
-- never be conflated (TR005's own highest-severity-risk fix: Listings'
-- own public-read function is the sole place that decides whether to
-- include intent_state, never a raw column read from any other component).
CREATE TABLE IF NOT EXISTS letsconnect_listings.listings (
  id                      uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id                text NOT NULL,                 -- letsconnect_identity.members(id), no cross-schema FK (§4)
  kind                    text NOT NULL CHECK (kind IN ('business','professional')),
  name                    text NOT NULL,
  headline                text,
  description             text,
  content_language        text CHECK (content_language IN ('en','hi','te')),  -- [TR042 gap]
  categories              text[] NOT NULL DEFAULT '{}',
  capabilities            text[] NOT NULL DEFAULT '{}',
  unmapped_labels         text[] NOT NULL DEFAULT '{}',
  services                jsonb NOT NULL DEFAULT '[]',
  locality                text NOT NULL,
  lat                     double precision,
  lng                     double precision,
  service_radius_km       smallint NOT NULL DEFAULT 10,
  service_mode            text NOT NULL DEFAULT 'both' CHECK (service_mode IN ('on_site','remote','both')),
  enquiry_pref            text NOT NULL DEFAULT 'enabled' CHECK (enquiry_pref IN ('enabled','disabled')),
  enquiry_disabled_reason text,
  opportunity_participation boolean NOT NULL DEFAULT true,
  discoverable            boolean NOT NULL DEFAULT true,   -- [FR02]
  partnership_open        boolean NOT NULL DEFAULT true,   -- [FR25]
  primary_phone           text,
  contact_verified        boolean NOT NULL DEFAULT false,  -- [FR07]
  setup_step              smallint NOT NULL DEFAULT 0,     -- [TR004 gap]
  experience_years        smallint,
  languages               text[] NOT NULL DEFAULT '{}',
  availability            text CHECK (availability IN ('now','this_week','later')),
  evidence_links          text[] NOT NULL DEFAULT '{}',
  rates                   text,
  intent_state            text CHECK (intent_state IN ('looking','open','curious','not_interested')), -- [FR05]
  intent_visible          boolean NOT NULL DEFAULT false,   -- [FR05] private by default
  capability_visible      boolean NOT NULL DEFAULT true,    -- [FR05] independent control
  state                   text NOT NULL DEFAULT 'draft' CHECK (state IN ('draft','submitted','active_unverified','active_verified','suspended','archived')),
  state_reason            text,
  verification_state      text NOT NULL DEFAULT 'not_started' CHECK (verification_state IN ('not_started','pending','verified','expiring','expired','rejected','revoked','disputed')),
  verification_document   text,
  verification_claim      text,
  verified_at             timestamptz,
  verification_expires_at timestamptz,
  credential_ref          jsonb,                           -- [FR06] {id,claim,issuer,verified_at,last_checked}
  image_url               text,
  cover_url               text,
  response_minutes        int,                              -- [FR28]
  distribution_limited    boolean NOT NULL DEFAULT false,   -- [TR040] auto-limit at report-merge time
  last_confirmed_at       timestamptz NOT NULL DEFAULT now(),
  published_at            timestamptz,
  search_tsv              tsvector,
  created_at              timestamptz NOT NULL DEFAULT now(),
  updated_at              timestamptz NOT NULL DEFAULT now(),
  UNIQUE (owner_id, name, locality)                         -- [FR01] duplicate rule
);
CREATE INDEX IF NOT EXISTS listings_search_idx ON letsconnect_listings.listings USING GIN (search_tsv);
CREATE INDEX IF NOT EXISTS listings_state_idx ON letsconnect_listings.listings (state, discoverable);
CREATE INDEX IF NOT EXISTS listings_owner_idx ON letsconnect_listings.listings (owner_id);
COMMENT ON TABLE letsconnect_listings.listings IS '[FR01-FR10] BusinessProfile/ProfessionalListingProfile. intent_state is private-sensitive (FR05) — never read outside this schema''s own public-read function.';

-- [FR02] disclosure is per-channel and independent of the listing's own
-- discoverability toggle.
CREATE TABLE IF NOT EXISTS letsconnect_listings.listing_contacts (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id  uuid NOT NULL REFERENCES letsconnect_listings.listings(id) ON DELETE CASCADE,
  channel     text NOT NULL CHECK (channel IN ('phone','whatsapp','email','website','address')),
  value       text NOT NULL,
  disclosure  text NOT NULL DEFAULT 'after_accept' CHECK (disclosure IN ('public','after_accept','hidden'))
);
CREATE INDEX IF NOT EXISTS listing_contacts_listing_idx ON letsconnect_listings.listing_contacts (listing_id);

-- [FR24/TR002/TR024] narrow, same-schema function: exposes an after_accept
-- contact ONLY when the caller (Enquiries & Partnerships' own composed read,
-- per TR024) has already independently confirmed acceptance in ITS OWN
-- schema and passes that fact in — this function never queries
-- letsconnect_enquiries itself (that would be the exact cross-schema join §4
-- forbids). p_disclose_after_accept is the caller's own, already-resolved
-- boolean, not derived here.
CREATE OR REPLACE FUNCTION letsconnect_listings.contacts_for_viewer(
  p_listing_id uuid, p_disclose_after_accept boolean
) RETURNS SETOF letsconnect_listings.listing_contacts
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = letsconnect_listings, pg_temp
AS $$
  SELECT * FROM letsconnect_listings.listing_contacts
  WHERE listing_id = p_listing_id
    AND (disclosure = 'public' OR (disclosure = 'after_accept' AND p_disclose_after_accept));
$$;
COMMENT ON FUNCTION letsconnect_listings.contacts_for_viewer(uuid, boolean) IS '[TR002/TR024] The single call site every enquiry/detail read uses for contact-channel visibility — never a second, independently-coded check.';

-- [FR07] listing-contact OTP — NOT authentication (Cross-cutting/TR007).
CREATE TABLE IF NOT EXISTS letsconnect_listings.otp_challenges (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  member_id    text NOT NULL,
  listing_id   uuid REFERENCES letsconnect_listings.listings(id) ON DELETE CASCADE,
  phone        text NOT NULL,
  code         text NOT NULL,
  attempts     smallint NOT NULL DEFAULT 0,
  expires_at   timestamptz NOT NULL,
  resend_after timestamptz NOT NULL,
  locked_until timestamptz,
  verified_at  timestamptz,
  created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS otp_challenges_listing_idx ON letsconnect_listings.otp_challenges (listing_id);
COMMENT ON TABLE letsconnect_listings.otp_challenges IS '[TR007] Ephemeral verification code state. Sensitive: private to the requesting member only, no operator visibility.';

-- [TR007 gap] a change to primary_phone must reset contact_verified.
CREATE OR REPLACE FUNCTION letsconnect_listings.reset_contact_verified() RETURNS trigger AS $$
BEGIN
  IF NEW.primary_phone IS DISTINCT FROM OLD.primary_phone THEN
    NEW.contact_verified := false;
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS listings_phone_change_resets_verified ON letsconnect_listings.listings;
CREATE TRIGGER listings_phone_change_resets_verified BEFORE UPDATE ON letsconnect_listings.listings
  FOR EACH ROW EXECUTE FUNCTION letsconnect_listings.reset_contact_verified();

-- [FR08, FR09, FR47] business-existence / professional-credential documents.
-- identifier_enc/image_url are the module's most identity-sensitive columns
-- (CCR07) — masked display + 30-day image_delete_after (TR008).
CREATE TABLE IF NOT EXISTS letsconnect_listings.verification_records (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id         uuid NOT NULL REFERENCES letsconnect_listings.listings(id) ON DELETE CASCADE,
  member_id          text NOT NULL,
  kind               text NOT NULL CHECK (kind IN ('business','credential')),
  document_type      text NOT NULL CHECK (document_type IN ('gst','udyam','pan','shops_est','credential')),
  identifier_masked  text,
  identifier_enc     text,
  image_url          text,
  credential_name    text,
  issuer             text,
  state              text NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','verified','rejected','needs_clearer_copy','revoked','expired')),
  reason_code        text,
  verifier_id        text,
  decided_at         timestamptz,
  expires_at         timestamptz,
  image_delete_after timestamptz,
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS verification_records_listing_idx ON letsconnect_listings.verification_records (listing_id);
COMMENT ON TABLE letsconnect_listings.verification_records IS '[TR008/TR009] Identity/credential-sensitive. Owner-only + verification-permission operator visibility.';

-- [FR16] Save/view on listings — natural extension of Listings & Verification
-- (same schema as listings, same owner, real FK).
CREATE TABLE IF NOT EXISTS letsconnect_listings.member_listing (
  member_id   text NOT NULL,
  listing_id  uuid NOT NULL REFERENCES letsconnect_listings.listings(id) ON DELETE CASCADE,
  saved_at    timestamptz,
  viewed_at   timestamptz,
  PRIMARY KEY (member_id, listing_id)
);

-- [MODULE-ARCHITECTURE-STANDARD §6, TR002/TR003/TR048] transactional outbox.
CREATE TABLE IF NOT EXISTS letsconnect_listings.outbox_event (
  id           bigserial PRIMARY KEY,
  event_type   text NOT NULL,
  payload      jsonb NOT NULL,
  published_at timestamptz,
  created_at   timestamptz NOT NULL DEFAULT now()
);

-- search + distance triggers/functions
CREATE OR REPLACE FUNCTION letsconnect_listings.listings_tsv_update() RETURNS trigger AS $$
BEGIN
  NEW.search_tsv :=
    setweight(to_tsvector('simple', coalesce(NEW.name,'')), 'A') ||
    setweight(to_tsvector('simple', array_to_string(NEW.categories || NEW.capabilities || NEW.unmapped_labels, ' ')), 'B') ||
    setweight(to_tsvector('simple', coalesce(NEW.description,'')), 'C') ||
    setweight(to_tsvector('simple', coalesce(NEW.locality,'')), 'C');
  NEW.updated_at := now();
  RETURN NEW;
END $$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS listings_tsv ON letsconnect_listings.listings;
CREATE TRIGGER listings_tsv BEFORE INSERT OR UPDATE ON letsconnect_listings.listings
  FOR EACH ROW EXECUTE FUNCTION letsconnect_listings.listings_tsv_update();

-- RLS
ALTER TABLE letsconnect_listings.listings ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS listings_visibility ON letsconnect_listings.listings;
CREATE POLICY listings_visibility ON letsconnect_listings.listings
  USING (state IN ('active_unverified','active_verified') OR owner_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('content'))
  WITH CHECK (owner_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('content'));

ALTER TABLE letsconnect_listings.listing_contacts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS listing_contacts_owner_or_public ON letsconnect_listings.listing_contacts;
CREATE POLICY listing_contacts_owner_or_public ON letsconnect_listings.listing_contacts
  USING (disclosure = 'public'
    OR EXISTS (SELECT 1 FROM letsconnect_listings.listings l WHERE l.id = listing_contacts.listing_id AND l.owner_id = current_setting('letsconnect.authz_context', true))
    OR letsconnect_identity.is_operator('content'));

ALTER TABLE letsconnect_listings.otp_challenges ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS otp_self_only ON letsconnect_listings.otp_challenges;
CREATE POLICY otp_self_only ON letsconnect_listings.otp_challenges
  USING (member_id = current_setting('letsconnect.authz_context', true));

ALTER TABLE letsconnect_listings.verification_records ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS verification_owner_or_verifier ON letsconnect_listings.verification_records;
CREATE POLICY verification_owner_or_verifier ON letsconnect_listings.verification_records
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('verification'));

ALTER TABLE letsconnect_listings.member_listing ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS member_listing_self ON letsconnect_listings.member_listing;
CREATE POLICY member_listing_self ON letsconnect_listings.member_listing
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL));

ALTER TABLE letsconnect_listings.outbox_event ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS outbox_insert_any ON letsconnect_listings.outbox_event;
CREATE POLICY outbox_insert_any ON letsconnect_listings.outbox_event FOR INSERT WITH CHECK (true);
DROP POLICY IF EXISTS outbox_select_dispatcher ON letsconnect_listings.outbox_event;
CREATE POLICY outbox_select_dispatcher ON letsconnect_listings.outbox_event FOR SELECT
  USING (current_setting('letsconnect.service_role', true) = 'dispatcher');

GRANT USAGE ON SCHEMA letsconnect_listings TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA letsconnect_listings TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_listings.contacts_for_viewer(uuid, boolean) TO letsconnect_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA letsconnect_listings TO letsconnect_app;

-- =============================================================================
-- 3. letsconnect_opportunities — Opportunities [FR11-FR14, FR55]
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_opportunities AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_opportunities.opportunities (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  poster_id             text NOT NULL,
  listing_id            uuid,                              -- letsconnect_listings.listings(id), no cross-schema FK
  title                 text NOT NULL,
  type                  text NOT NULL CHECK (type IN ('employment','freelance','local_service','partnership','training','community')),
  description           text,
  content_language      text CHECK (content_language IN ('en','hi','te')),  -- [TR042 gap]
  requirements          text,
  compensation          text,
  value_amount          numeric,
  location              text,
  lat                   double precision,
  lng                   double precision,
  work_mode             text CHECK (work_mode IN ('on_site','remote','both')),
  timing                text,
  eligibility           jsonb NOT NULL DEFAULT '{}',
  required_capabilities text[] NOT NULL DEFAULT '{}',
  response_method       text CHECK (response_method IN ('in_app','external')),
  deadline              timestamptz,
  source_segment        text NOT NULL CHECK (source_segment IN ('community','public')),
  source_name           text,
  source_url            text,
  source_unreachable    boolean NOT NULL DEFAULT false,
  entry_mode            text NOT NULL DEFAULT 'create' CHECK (entry_mode IN ('create','share','upload')),
  raw_input             text,
  raw_image_url         text,
  unconfirmed_fields    text[] NOT NULL DEFAULT '{}',        -- [FR12]
  confirmed_fields      text[] NOT NULL DEFAULT '{}',
  state                 text NOT NULL DEFAULT 'draft' CHECK (state IN ('draft','pending_review','active','paused','stale','expired','closed','removed')),
  state_reason          text,
  distribution_limited  boolean NOT NULL DEFAULT false,      -- [TR040] auto-limit
  image_url             text,
  -- [018] typed fields per type (all nullable; money in paise). `compensation`
  -- above stays and is kept in sync as a derived display string.
  salary_min_paise      bigint CHECK (salary_min_paise IS NULL OR salary_min_paise >= 0),          -- employment
  salary_max_paise      bigint CHECK (salary_max_paise IS NULL OR salary_max_paise >= 0),
  incentive_type        text CHECK (incentive_type IS NULL OR incentive_type IN ('none','fixed_plus_incentive','incentive_only')),
  incentive_max_paise   bigint CHECK (incentive_max_paise IS NULL OR incentive_max_paise >= 0),
  openings              smallint CHECK (openings IS NULL OR openings >= 1),
  shift                 text CHECK (shift IS NULL OR shift IN ('day','night','rotational','flexible')),
  job_timings           text,
  interview_details     text,
  min_qualification     text CHECK (min_qualification IS NULL OR min_qualification IN ('below_10th','10th','12th','diploma','iti','graduate','postgraduate','any')),
  english_level         text CHECK (english_level IS NULL OR english_level IN ('none','basic','good','fluent')),
  experience_min_months smallint CHECK (experience_min_months IS NULL OR experience_min_months >= 0),
  experience_max_months smallint CHECK (experience_max_months IS NULL OR experience_max_months >= 0),
  requires_assets       text[] NOT NULL DEFAULT '{}',
  budget_type           text CHECK (budget_type IS NULL OR budget_type IN ('fixed','hourly')),                -- freelance
  budget_min_paise      bigint CHECK (budget_min_paise IS NULL OR budget_min_paise >= 0),
  budget_max_paise      bigint CHECK (budget_max_paise IS NULL OR budget_max_paise >= 0),
  hourly_rate_min_paise bigint CHECK (hourly_rate_min_paise IS NULL OR hourly_rate_min_paise >= 0),
  hourly_rate_max_paise bigint CHECK (hourly_rate_max_paise IS NULL OR hourly_rate_max_paise >= 0),
  duration              text CHECK (duration IS NULL OR duration IN ('under_1_week','1_4_weeks','1_3_months','3_6_months','over_6_months','ongoing')),
  experience_level      text CHECK (experience_level IS NULL OR experience_level IN ('entry','intermediate','expert')),
  screening_questions   jsonb NOT NULL DEFAULT '[]',                                                          -- [{id, text}], max 5
  preferred_date        date,                                                                                 -- local_service
  budget_paise          bigint CHECK (budget_paise IS NULL OR budget_paise >= 0),
  urgency               text CHECK (urgency IS NULL OR urgency IN ('today','this_week','flexible')),
  last_confirmed_at     timestamptz NOT NULL DEFAULT now(),
  reminder_sent_at      timestamptz,
  published_at          timestamptz,
  search_tsv            tsvector,
  created_at            timestamptz NOT NULL DEFAULT now(),
  updated_at            timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS opportunities_search_idx ON letsconnect_opportunities.opportunities USING GIN (search_tsv);
CREATE INDEX IF NOT EXISTS opportunities_state_idx ON letsconnect_opportunities.opportunities (state, source_segment);
CREATE INDEX IF NOT EXISTS opportunities_poster_idx ON letsconnect_opportunities.opportunities (poster_id);

CREATE TABLE IF NOT EXISTS letsconnect_opportunities.member_opportunity (  -- [FR55]
  member_id       text NOT NULL,
  opportunity_id  uuid NOT NULL REFERENCES letsconnect_opportunities.opportunities(id) ON DELETE CASCADE,
  saved_at        timestamptz,
  viewed_at       timestamptz,
  hidden_at       timestamptz,
  hidden_reason   text CHECK (hidden_reason IN ('too_far','wrong_type','not_my_capability','value_too_low','wrong_timing','already_found','not_interested')),
  shared_at       timestamptz,
  external_opened_at timestamptz,
  completed_at    timestamptz,
  PRIMARY KEY (member_id, opportunity_id)
);

CREATE TABLE IF NOT EXISTS letsconnect_opportunities.outbox_event (  -- [TR013]
  id           bigserial PRIMARY KEY,
  event_type   text NOT NULL,
  payload      jsonb NOT NULL,
  published_at timestamptz,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION letsconnect_opportunities.opportunities_tsv_update() RETURNS trigger AS $$
BEGIN
  NEW.search_tsv :=
    setweight(to_tsvector('simple', coalesce(NEW.title,'')), 'A') ||
    setweight(to_tsvector('simple', array_to_string(NEW.required_capabilities, ' ')), 'B') ||
    setweight(to_tsvector('simple', coalesce(NEW.description,'') || ' ' || coalesce(NEW.requirements,'')), 'C') ||
    setweight(to_tsvector('simple', coalesce(NEW.location,'')), 'C');
  NEW.updated_at := now();
  RETURN NEW;
END $$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS opportunities_tsv ON letsconnect_opportunities.opportunities;
CREATE TRIGGER opportunities_tsv BEFORE INSERT OR UPDATE ON letsconnect_opportunities.opportunities
  FOR EACH ROW EXECUTE FUNCTION letsconnect_opportunities.opportunities_tsv_update();

ALTER TABLE letsconnect_opportunities.opportunities ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS opportunities_visibility ON letsconnect_opportunities.opportunities;
CREATE POLICY opportunities_visibility ON letsconnect_opportunities.opportunities
  USING (state IN ('active','paused','stale') OR poster_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('content'))
  WITH CHECK (poster_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('content'));

ALTER TABLE letsconnect_opportunities.member_opportunity ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS member_opportunity_self ON letsconnect_opportunities.member_opportunity;
CREATE POLICY member_opportunity_self ON letsconnect_opportunities.member_opportunity
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL));

ALTER TABLE letsconnect_opportunities.outbox_event ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS outbox_insert_any ON letsconnect_opportunities.outbox_event;
CREATE POLICY outbox_insert_any ON letsconnect_opportunities.outbox_event FOR INSERT WITH CHECK (true);
DROP POLICY IF EXISTS outbox_select_dispatcher ON letsconnect_opportunities.outbox_event;
CREATE POLICY outbox_select_dispatcher ON letsconnect_opportunities.outbox_event FOR SELECT
  USING (current_setting('letsconnect.service_role', true) = 'dispatcher');

GRANT USAGE ON SCHEMA letsconnect_opportunities TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA letsconnect_opportunities TO letsconnect_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA letsconnect_opportunities TO letsconnect_app;

-- =============================================================================
-- 4. letsconnect_enquiries — Enquiries & Partnerships [FR22-FR26]
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_enquiries AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_enquiries.enquiries (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sender_id          text NOT NULL,
  provider_id        text NOT NULL,
  listing_id         uuid,                                  -- no cross-schema FK
  opportunity_id     uuid,                                  -- no cross-schema FK
  action_type        text NOT NULL CHECK (action_type IN ('enquire','apply','propose','contact','register')),
  sub_choice         text,
  state              text NOT NULL DEFAULT 'open' CHECK (state IN ('open','awaiting_response','in_progress','resolved','closed','withdrawn','restricted')),
  delivered          boolean NOT NULL DEFAULT true,
  safety_notice_seen boolean NOT NULL DEFAULT false,
  first_reply_at     timestamptz,
  state_reason       text,                                   -- [TR023] e.g. 'no_response_yet', never overwrites state itself
  -- [018] structured proposal/application and the poster's pipeline stage
  -- (separate from the thread `state`; hiring also accepts the thread).
  bid_amount_paise   bigint CHECK (bid_amount_paise IS NULL OR bid_amount_paise > 0),
  bid_type           text CHECK (bid_type IS NULL OR bid_type IN ('fixed','hourly')),
  timeline_days      smallint CHECK (timeline_days IS NULL OR timeline_days > 0),
  milestones         jsonb NOT NULL DEFAULT '[]',              -- [{title, amount_paise, due_days}]
  screening_answers  jsonb NOT NULL DEFAULT '[]',              -- [{question_id, answer}]
  applied_via        text NOT NULL DEFAULT 'form' CHECK (applied_via IN ('form','one_tap','voice','agent')),
  profile_snapshot   jsonb,                                    -- sender's profile at the moment of applying
  stage              text NOT NULL DEFAULT 'new' CHECK (stage IN ('new','shortlisted','hired','declined')),
  stage_changed_at   timestamptz,
  last_activity_at   timestamptz NOT NULL DEFAULT now(),
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now(),
  CHECK (listing_id IS NOT NULL OR opportunity_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS enquiries_sender_idx ON letsconnect_enquiries.enquiries (sender_id, state);
CREATE INDEX IF NOT EXISTS enquiries_provider_idx ON letsconnect_enquiries.enquiries (provider_id, state);
-- [TR022 gap] one open enquiry per (sender, target) — database-enforced, not
-- only an application check a race condition could bypass.
CREATE UNIQUE INDEX IF NOT EXISTS enquiries_one_open_per_target
  ON letsconnect_enquiries.enquiries (sender_id, COALESCE(listing_id::text, opportunity_id::text))
  WHERE state NOT IN ('resolved','closed','withdrawn');
-- [018] the poster's applicant list reads by opportunity and stage.
CREATE INDEX IF NOT EXISTS enquiries_opportunity_stage_idx
  ON letsconnect_enquiries.enquiries (opportunity_id, stage, created_at DESC)
  WHERE opportunity_id IS NOT NULL;
-- [018] applicant.shortlisted|hired|declined domain events (see migrations/018 for the trigger body).

CREATE TABLE IF NOT EXISTS letsconnect_enquiries.enquiry_messages (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enquiry_id     uuid NOT NULL REFERENCES letsconnect_enquiries.enquiries(id) ON DELETE CASCADE,
  sender_id      text NOT NULL,
  body           text NOT NULL CHECK (char_length(body) BETWEEN 1 AND 1000),
  content_language text CHECK (content_language IN ('en','hi','te')),  -- [TR042 gap]
  attachment_url text,
  system_note    boolean NOT NULL DEFAULT false,
  -- [018] generated messages (one-tap application): rendered per reader's language
  template_key    text,
  template_params jsonb,
  created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS enquiry_messages_enquiry_idx ON letsconnect_enquiries.enquiry_messages (enquiry_id);

CREATE TABLE IF NOT EXISTS letsconnect_enquiries.blocks (  -- [FR24, FR39]
  blocker_id  text NOT NULL,
  blocked_id  text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (blocker_id, blocked_id)
);

CREATE TABLE IF NOT EXISTS letsconnect_enquiries.partnership_requests (  -- [FR25, FR26]
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sender_id            text NOT NULL,
  recipient_id         text NOT NULL,
  sender_listing_id    uuid NOT NULL,                        -- no cross-schema FK
  recipient_listing_id uuid NOT NULL,                        -- no cross-schema FK
  need                 text NOT NULL,
  offer                text NOT NULL,
  expectations         text NOT NULL,
  content_language     text CHECK (content_language IN ('en','hi','te')),  -- [TR042 gap]
  category             text NOT NULL,
  locality             text NOT NULL,
  timing               text NOT NULL,
  next_step            text NOT NULL,
  state                text NOT NULL DEFAULT 'pending' CHECK (state IN ('draft','pending','accepted','declined','withdrawn','restricted','closed')),
  decided_at           timestamptz,
  created_at           timestamptz NOT NULL DEFAULT now(),
  updated_at           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS partnership_requests_sender_idx ON letsconnect_enquiries.partnership_requests (sender_id, state);

ALTER TABLE letsconnect_enquiries.enquiries ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS enquiries_participants ON letsconnect_enquiries.enquiries;
CREATE POLICY enquiries_participants ON letsconnect_enquiries.enquiries
  USING (sender_id = current_setting('letsconnect.authz_context', true) OR provider_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('moderation'))
  WITH CHECK (sender_id = current_setting('letsconnect.authz_context', true) OR provider_id = current_setting('letsconnect.authz_context', true));

ALTER TABLE letsconnect_enquiries.enquiry_messages ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS enquiry_messages_participants ON letsconnect_enquiries.enquiry_messages;
CREATE POLICY enquiry_messages_participants ON letsconnect_enquiries.enquiry_messages
  USING (EXISTS (SELECT 1 FROM letsconnect_enquiries.enquiries e WHERE e.id = enquiry_messages.enquiry_id
                 AND (e.sender_id = current_setting('letsconnect.authz_context', true) OR e.provider_id = current_setting('letsconnect.authz_context', true)))
         OR letsconnect_identity.is_operator('moderation'));

ALTER TABLE letsconnect_enquiries.blocks ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS blocks_blocker_only ON letsconnect_enquiries.blocks;
CREATE POLICY blocks_blocker_only ON letsconnect_enquiries.blocks
  USING (blocker_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('moderation'));

ALTER TABLE letsconnect_enquiries.partnership_requests ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS partnership_participants ON letsconnect_enquiries.partnership_requests;
CREATE POLICY partnership_participants ON letsconnect_enquiries.partnership_requests
  USING (sender_id = current_setting('letsconnect.authz_context', true) OR recipient_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL))
  WITH CHECK (sender_id = current_setting('letsconnect.authz_context', true));

GRANT USAGE ON SCHEMA letsconnect_enquiries TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA letsconnect_enquiries TO letsconnect_app;

-- =============================================================================
-- 5. letsconnect_reviews — Reviews & Reputation [FR27-FR29]
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_reviews AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_reviews.review_invites (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  interaction_kind  text NOT NULL CHECK (interaction_kind IN ('enquiry','partnership')),
  interaction_id    uuid NOT NULL,                            -- no cross-schema FK (polymorphic + cross-schema)
  member_id         text NOT NULL,
  subject_listing_id uuid,                                    -- no cross-schema FK
  subject_member_id text NOT NULL,
  expires_at        timestamptz NOT NULL,
  used_at           timestamptz,
  created_at        timestamptz NOT NULL DEFAULT now(),
  UNIQUE (interaction_kind, interaction_id, member_id)
);

CREATE TABLE IF NOT EXISTS letsconnect_reviews.reviews (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  interaction_kind   text NOT NULL CHECK (interaction_kind IN ('enquiry','partnership')),
  interaction_id     uuid NOT NULL,
  author_id          text NOT NULL,
  subject_listing_id uuid,
  subject_member_id  text NOT NULL,
  recommend          boolean NOT NULL,
  tags               text[] NOT NULL DEFAULT '{}' CHECK (cardinality(tags) <= 3),
  comment            text CHECK (comment IS NULL OR char_length(comment) BETWEEN 20 AND 500),
  content_language   text CHECK (content_language IN ('en','hi','te')),  -- [TR042 gap]
  state              text NOT NULL DEFAULT 'published' CHECK (state IN ('published','disputed','hidden','removed')),
  created_at         timestamptz NOT NULL DEFAULT now(),
  UNIQUE (interaction_kind, interaction_id, author_id)
);
CREATE INDEX IF NOT EXISTS reviews_subject_idx ON letsconnect_reviews.reviews (subject_member_id, state);

CREATE TABLE IF NOT EXISTS letsconnect_reviews.review_disputes (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  review_id   uuid NOT NULL REFERENCES letsconnect_reviews.reviews(id) ON DELETE CASCADE,
  disputer_id text NOT NULL,
  reason      text NOT NULL CHECK (reason IN ('retaliation','manipulation','not_the_interaction','abusive')),
  outcome     text CHECK (outcome IN ('published','hidden','removed')),
  case_id     uuid,                                            -- no cross-schema FK (letsconnect_trust_safety)
  decided_at  timestamptz,
  created_at  timestamptz NOT NULL DEFAULT now(),
  UNIQUE (review_id)
);

ALTER TABLE letsconnect_reviews.review_invites ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS review_invites_self ON letsconnect_reviews.review_invites;
CREATE POLICY review_invites_self ON letsconnect_reviews.review_invites
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL));

ALTER TABLE letsconnect_reviews.reviews ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS reviews_published_or_party ON letsconnect_reviews.reviews;
CREATE POLICY reviews_published_or_party ON letsconnect_reviews.reviews
  USING (state = 'published' OR author_id = current_setting('letsconnect.authz_context', true) OR subject_member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('moderation'))
  WITH CHECK (author_id = current_setting('letsconnect.authz_context', true));
-- [TR029] Reviews & Reputation exposes NO write path for the review's own
-- subject at all — enforced structurally: WITH CHECK only ever admits
-- author_id = self, never subject_member_id = self, so a bug cannot grant a
-- provider self-hide/self-edit capability even at the RLS layer.

ALTER TABLE letsconnect_reviews.review_disputes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS review_disputes_party ON letsconnect_reviews.review_disputes;
CREATE POLICY review_disputes_party ON letsconnect_reviews.review_disputes
  USING (disputer_id = current_setting('letsconnect.authz_context', true)
    OR EXISTS (SELECT 1 FROM letsconnect_reviews.reviews r WHERE r.id = review_disputes.review_id AND r.subject_member_id = current_setting('letsconnect.authz_context', true))
    OR letsconnect_identity.is_operator('moderation'));

GRANT USAGE ON SCHEMA letsconnect_reviews TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA letsconnect_reviews TO letsconnect_app;

-- =============================================================================
-- 6. letsconnect_commercial — Commercial [FR30-FR35, FR49, FR54]
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_commercial AUTHORIZATION letsconnect_owner;

-- [TR049] insert-only: never UPDATE an existing (id,version) row with orders
-- against it — enforced by having no route capable of it (app layer); the
-- versioned composite PK below is the DB-level half of that guarantee.
CREATE TABLE IF NOT EXISTS letsconnect_commercial.products (
  id             text NOT NULL,
  version        int NOT NULL DEFAULT 1,
  kind           text NOT NULL CHECK (kind IN ('boost','workspace','campaign')),
  name           text NOT NULL,
  description    text,
  duration_days  int,
  billing        text NOT NULL CHECK (billing IN ('one_time','monthly','annual')),
  price_paise    bigint NOT NULL,
  tax_rate_bp    int NOT NULL DEFAULT 1800,
  capabilities   text[] NOT NULL DEFAULT '{}',
  active         boolean NOT NULL DEFAULT true,
  created_at     timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (id, version)
);

CREATE TABLE IF NOT EXISTS letsconnect_commercial.campaigns (  -- [FR35]
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id       text NOT NULL,                          -- uuid stored as text; no cross-schema FK
  owner_id         text NOT NULL,
  name             text NOT NULL,
  product_id       text NOT NULL,
  product_version  int NOT NULL,
  budget_paise     bigint NOT NULL,
  tax_paise        bigint NOT NULL,
  starts_at        timestamptz NOT NULL,
  ends_at          timestamptz NOT NULL,
  audience         jsonb NOT NULL DEFAULT '{}',
  item_refs        jsonb NOT NULL DEFAULT '[]',             -- [{kind,id}] up to 10, app-validated
  state            text NOT NULL DEFAULT 'draft' CHECK (state IN ('draft','awaiting_payment','active','completed','cancelled','refunded')),
  payment_order_id uuid,                                    -- no cross-schema FK (letsconnect_payments)
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (product_id, product_version) REFERENCES letsconnect_commercial.products(id, version)
);

CREATE TABLE IF NOT EXISTS letsconnect_commercial.promotions (  -- [FR30, FR31]
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id         text NOT NULL,
  target_kind      text NOT NULL CHECK (target_kind IN ('listing','opportunity')),
  target_id        uuid NOT NULL,                           -- no cross-schema FK
  product_id       text NOT NULL,
  product_version  int NOT NULL,
  price_paise      bigint NOT NULL,
  tax_paise        bigint NOT NULL,
  audience         jsonb NOT NULL DEFAULT '{}',
  state            text NOT NULL DEFAULT 'draft' CHECK (state IN ('draft','awaiting_payment','scheduled','active','paused','completed','cancelled','rejected','refunded')),
  starts_at        timestamptz,
  ends_at          timestamptz,
  paused_at        timestamptz,
  credit_paise     bigint NOT NULL DEFAULT 0,
  campaign_id      uuid REFERENCES letsconnect_commercial.campaigns(id),  -- [TR035 gap] now a real, same-schema FK
  payment_order_id uuid,                                     -- no cross-schema FK (letsconnect_payments — CCR13 swap seam)
  reject_reason    text,
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (product_id, product_version) REFERENCES letsconnect_commercial.products(id, version)
);
CREATE INDEX IF NOT EXISTS promotions_target_idx ON letsconnect_commercial.promotions (target_kind, target_id);
CREATE INDEX IF NOT EXISTS promotions_owner_idx ON letsconnect_commercial.promotions (owner_id);

-- [TR031 gap] generalized, kind-agnostic history — replaces the draft's
-- promotion-only history table so an Entitlement's state changes are also
-- owner-visible, per FR31's own text covering "a Promotion or Entitlement."
CREATE TABLE IF NOT EXISTS letsconnect_commercial.commercial_order_history (
  id          bigserial PRIMARY KEY,
  order_kind  text NOT NULL CHECK (order_kind IN ('promotion','entitlement')),
  order_id    uuid NOT NULL,
  from_state  text,
  to_state    text NOT NULL,
  reason      text,
  at          timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS commercial_order_history_order_idx ON letsconnect_commercial.commercial_order_history (order_kind, order_id);

CREATE TABLE IF NOT EXISTS letsconnect_commercial.entitlements (  -- [FR33]
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id           text NOT NULL,                        -- no cross-schema FK
  owner_id             text NOT NULL,
  product_id           text NOT NULL,
  product_version      int NOT NULL,
  price_paise          bigint NOT NULL,
  tax_paise            bigint NOT NULL,
  state                text NOT NULL DEFAULT 'awaiting_payment' CHECK (state IN ('awaiting_payment','active','paused','cancelled','completed','refunded')),
  starts_at            timestamptz,
  renews_at            timestamptz,
  grace_until          timestamptz,
  cancel_at_period_end boolean NOT NULL DEFAULT false,
  renewal_reminder_at  timestamptz,
  renewal_reminder_acked_at timestamptz,     -- [TR054] renewal job's own guard — never fires charge without this
  payment_order_id     uuid,
  created_at           timestamptz NOT NULL DEFAULT now(),
  updated_at           timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (product_id, product_version) REFERENCES letsconnect_commercial.products(id, version)
);
CREATE INDEX IF NOT EXISTS entitlements_owner_idx ON letsconnect_commercial.entitlements (owner_id);

CREATE TABLE IF NOT EXISTS letsconnect_commercial.workspace_members (  -- [FR34]
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id  text NOT NULL,                                 -- no cross-schema FK
  member_id   text,
  phone       text NOT NULL,
  role        text NOT NULL CHECK (role IN ('admin','operator')),
  state       text NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','active','revoked','expired')),
  invited_by  text NOT NULL,
  invited_at  timestamptz NOT NULL DEFAULT now(),
  accepted_at timestamptz,
  revoked_at  timestamptz,
  expires_at  timestamptz NOT NULL DEFAULT now() + INTERVAL '30 days'
);
CREATE INDEX IF NOT EXISTS workspace_members_listing_idx ON letsconnect_commercial.workspace_members (listing_id, state);

-- [MODULE-ARCHITECTURE-STANDARD §4] same-schema helper — reads ONLY
-- workspace_members (which Commercial owns), never listings' own ownership
-- column, so it is not a cross-schema join.
CREATE OR REPLACE FUNCTION letsconnect_commercial.is_workspace_collaborator(p_listing_id text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = letsconnect_commercial, pg_temp
AS $$
  SELECT EXISTS (
    SELECT 1 FROM letsconnect_commercial.workspace_members wm
    WHERE wm.listing_id = p_listing_id
      AND wm.member_id = current_setting('letsconnect.authz_context', true)
      AND wm.state = 'active'
  );
$$;

CREATE TABLE IF NOT EXISTS letsconnect_commercial.impressions (  -- [FR32]
  id          bigserial PRIMARY KEY,
  target_kind text NOT NULL,
  target_id   uuid NOT NULL,
  member_id   text,
  surface     text NOT NULL,
  sponsored   boolean NOT NULL DEFAULT false,
  kind        text NOT NULL CHECK (kind IN ('impression','view','save','enquiry','outcome')),
  at          timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS impressions_target_idx ON letsconnect_commercial.impressions (target_kind, target_id, at);

-- [TR032] the app has already verified target ownership via Listings/
-- Opportunities' own interface BEFORE calling this — this function itself
-- performs no cross-schema ownership check (that would violate §4); it only
-- returns the aggregate the already-authorized caller asked for.
CREATE OR REPLACE FUNCTION letsconnect_commercial.impressions_report(p_target_kind text, p_target_id uuid)
RETURNS TABLE(day date, sponsored boolean, kind text, n bigint)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = letsconnect_commercial, pg_temp
AS $$
  SELECT date_trunc('day', at)::date, sponsored, kind, count(*)
  FROM letsconnect_commercial.impressions
  WHERE target_kind = p_target_kind AND target_id = p_target_id
  GROUP BY 1,2,3;
$$;

CREATE TABLE IF NOT EXISTS letsconnect_commercial.outbox_event (  -- [TR030]
  id           bigserial PRIMARY KEY,
  event_type   text NOT NULL,
  payload      jsonb NOT NULL,
  published_at timestamptz,
  created_at   timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE letsconnect_commercial.campaigns ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS campaigns_owner_or_workspace ON letsconnect_commercial.campaigns;
CREATE POLICY campaigns_owner_or_workspace ON letsconnect_commercial.campaigns
  USING (owner_id = current_setting('letsconnect.authz_context', true) OR letsconnect_commercial.is_workspace_collaborator(listing_id) OR letsconnect_identity.is_operator('commercial'))
  WITH CHECK (owner_id = current_setting('letsconnect.authz_context', true) OR letsconnect_commercial.is_workspace_collaborator(listing_id));

ALTER TABLE letsconnect_commercial.promotions ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS promotions_owner_or_workspace ON letsconnect_commercial.promotions;
CREATE POLICY promotions_owner_or_workspace ON letsconnect_commercial.promotions
  USING (owner_id = current_setting('letsconnect.authz_context', true)
    OR (target_kind = 'listing' AND letsconnect_commercial.is_workspace_collaborator(target_id::text))
    OR letsconnect_identity.is_operator('commercial'))
  WITH CHECK (owner_id = current_setting('letsconnect.authz_context', true) OR (target_kind = 'listing' AND letsconnect_commercial.is_workspace_collaborator(target_id::text)));

ALTER TABLE letsconnect_commercial.commercial_order_history ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS order_history_visible_to_owner ON letsconnect_commercial.commercial_order_history;
CREATE POLICY order_history_visible_to_owner ON letsconnect_commercial.commercial_order_history
  USING (letsconnect_identity.is_operator('commercial')
    OR (order_kind = 'promotion' AND EXISTS (SELECT 1 FROM letsconnect_commercial.promotions p WHERE p.id = commercial_order_history.order_id AND p.owner_id = current_setting('letsconnect.authz_context', true)))
    OR (order_kind = 'entitlement' AND EXISTS (SELECT 1 FROM letsconnect_commercial.entitlements e WHERE e.id = commercial_order_history.order_id AND e.owner_id = current_setting('letsconnect.authz_context', true))));

ALTER TABLE letsconnect_commercial.entitlements ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS entitlements_owner_or_workspace ON letsconnect_commercial.entitlements;
CREATE POLICY entitlements_owner_or_workspace ON letsconnect_commercial.entitlements
  USING (owner_id = current_setting('letsconnect.authz_context', true) OR letsconnect_commercial.is_workspace_collaborator(listing_id) OR letsconnect_identity.is_operator('commercial'))
  WITH CHECK (owner_id = current_setting('letsconnect.authz_context', true));

ALTER TABLE letsconnect_commercial.workspace_members ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS workspace_members_visible ON letsconnect_commercial.workspace_members;
CREATE POLICY workspace_members_visible ON letsconnect_commercial.workspace_members
  USING (invited_by = current_setting('letsconnect.authz_context', true) OR member_id = current_setting('letsconnect.authz_context', true)
    OR letsconnect_commercial.is_workspace_collaborator(listing_id) OR letsconnect_identity.is_operator('commercial'));

ALTER TABLE letsconnect_commercial.impressions ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS impressions_insert_any ON letsconnect_commercial.impressions;
CREATE POLICY impressions_insert_any ON letsconnect_commercial.impressions FOR INSERT WITH CHECK (true);
DROP POLICY IF EXISTS impressions_select_operator_only ON letsconnect_commercial.impressions;
CREATE POLICY impressions_select_operator_only ON letsconnect_commercial.impressions FOR SELECT
  USING (letsconnect_identity.is_operator('commercial') OR letsconnect_identity.is_operator('analytics'));
-- Owner-facing reporting reads via impressions_report() (SECURITY DEFINER)
-- after the app has verified target ownership through Listings/Opportunities'
-- own interface — never a direct table SELECT from a non-operator caller.

ALTER TABLE letsconnect_commercial.outbox_event ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS outbox_insert_any ON letsconnect_commercial.outbox_event;
CREATE POLICY outbox_insert_any ON letsconnect_commercial.outbox_event FOR INSERT WITH CHECK (true);
DROP POLICY IF EXISTS outbox_select_dispatcher ON letsconnect_commercial.outbox_event;
CREATE POLICY outbox_select_dispatcher ON letsconnect_commercial.outbox_event FOR SELECT
  USING (current_setting('letsconnect.service_role', true) = 'dispatcher');

GRANT USAGE ON SCHEMA letsconnect_commercial TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA letsconnect_commercial TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_commercial.is_workspace_collaborator(text) TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_commercial.impressions_report(text, uuid) TO letsconnect_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA letsconnect_commercial TO letsconnect_app;

-- =============================================================================
-- 7. letsconnect_payments — Payment Bridge [FR51] — the CCR13 swap seam, isolated
-- on purpose from Commercial's own business rules.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_payments AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_payments.payment_orders (
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  kind                text NOT NULL CHECK (kind IN ('promotion','entitlement','campaign','contract_milestone')),  -- contract_milestone: migration 021
  ref_id              uuid NOT NULL,                          -- no cross-schema FK
  member_id           text NOT NULL,
  amount_paise        bigint NOT NULL,
  tax_paise           bigint NOT NULL,
  currency            text NOT NULL DEFAULT 'INR',
  gateway             text NOT NULL,
  gateway_order_ref   text,
  gateway_payment_ref text,
  idempotency_key     text NOT NULL UNIQUE,                   -- [TR051] DB-enforced, not app-logic-only
  state               text NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','succeeded','failed','refunded')),
  refund_paise        bigint NOT NULL DEFAULT 0,
  refund_ref          text,
  webhook_events      jsonb NOT NULL DEFAULT '[]',             -- [TR051] dedup by event id, reconciles out-of-order events
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS payment_orders_member_idx ON letsconnect_payments.payment_orders (member_id);
COMMENT ON TABLE letsconnect_payments.payment_orders IS '[TR051] No field on this table is capable of holding raw card/bank credentials by construction — hosted/tokenized checkout only.';

ALTER TABLE letsconnect_payments.payment_orders ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS payment_orders_owner_or_operator ON letsconnect_payments.payment_orders;
CREATE POLICY payment_orders_owner_or_operator ON letsconnect_payments.payment_orders
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('commercial'));

GRANT USAGE ON SCHEMA letsconnect_payments TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA letsconnect_payments TO letsconnect_app;

-- =============================================================================
-- 8. letsconnect_privacy — Privacy & Consent [FR36-FR38, FR53]
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_privacy AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_privacy.privacy_settings (
  member_id             text PRIMARY KEY,
  capability_visible    boolean NOT NULL DEFAULT true,
  seeking_visible       boolean NOT NULL DEFAULT false,
  contact_disclosure    text NOT NULL DEFAULT 'after_accept' CHECK (contact_disclosure IN ('public','after_accept','hidden')),
  discoverable          boolean NOT NULL DEFAULT true,
  notifications_enabled boolean NOT NULL DEFAULT true,
  commercial_comms      boolean NOT NULL DEFAULT false,
  behavioral_analytics  boolean NOT NULL DEFAULT true,
  digest_enabled        boolean NOT NULL DEFAULT true,
  digest_hour           smallint NOT NULL DEFAULT 19,
  muted_types           text[] NOT NULL DEFAULT '{}',
  prompted              text[] NOT NULL DEFAULT '{}',
  updated_at            timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS letsconnect_privacy.legal_documents (  -- [FR53]
  id           serial PRIMARY KEY,
  kind         text NOT NULL CHECK (kind IN ('privacy','terms')),
  version      int NOT NULL,
  language     text NOT NULL CHECK (language IN ('en','hi','te')),
  title        text NOT NULL,
  body         text NOT NULL,
  published_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (kind, version, language)
);

CREATE TABLE IF NOT EXISTS letsconnect_privacy.acceptances (
  member_id   text NOT NULL,
  kind        text NOT NULL,
  version     int NOT NULL,
  accepted_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (member_id, kind, version)
);

-- [TR053] The gate every gated action (TR003 listing submit, TR022 enquiry
-- submit) calls BEFORE proceeding — enforced at the call site, never only a
-- client-side redirect.
CREATE OR REPLACE FUNCTION letsconnect_privacy.has_accepted(p_member_id text, p_kind text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = letsconnect_privacy, pg_temp
AS $$
  SELECT EXISTS (
    SELECT 1 FROM letsconnect_privacy.acceptances a
    JOIN letsconnect_privacy.legal_documents d ON d.kind = a.kind AND d.version = a.version
    WHERE a.member_id = p_member_id AND a.kind = p_kind
      AND d.version = (SELECT max(version) FROM letsconnect_privacy.legal_documents WHERE kind = p_kind)
  );
$$;

CREATE TABLE IF NOT EXISTS letsconnect_privacy.data_requests (  -- [FR37]
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  member_id           text NOT NULL,
  kind                text NOT NULL CHECK (kind IN ('export','delete','withdraw','correct')),
  state               text NOT NULL DEFAULT 'received' CHECK (state IN ('received','in_progress','ready','completed','failed','blocked')),
  detail              text,
  file_url            text,
  retained_categories text[] NOT NULL DEFAULT '{}',
  due_at              timestamptz,
  completed_at        timestamptz,
  created_at          timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE letsconnect_privacy.data_requests IS '[TR037] kind=delete anonymizes letsconnect_identity.members in place (see that table''s comment) — never a cascading hard delete. Deferred while a paid promotions/entitlements row is active (TR031).';

CREATE TABLE IF NOT EXISTS letsconnect_privacy.derived_preferences (  -- [FR38]
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  member_id   text NOT NULL,
  key         text NOT NULL,
  value       jsonb NOT NULL,
  evidence    text NOT NULL,
  source      text NOT NULL,
  state       text NOT NULL DEFAULT 'proposed' CHECK (state IN ('proposed','active','declined','removed')),
  proposed_at timestamptz NOT NULL DEFAULT now(),
  decided_at  timestamptz
);

ALTER TABLE letsconnect_privacy.privacy_settings ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS privacy_settings_self_only ON letsconnect_privacy.privacy_settings;
CREATE POLICY privacy_settings_self_only ON letsconnect_privacy.privacy_settings
  USING (member_id = current_setting('letsconnect.authz_context', true));

ALTER TABLE letsconnect_privacy.acceptances ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS acceptances_self_or_operator ON letsconnect_privacy.acceptances;
CREATE POLICY acceptances_self_or_operator ON letsconnect_privacy.acceptances
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL));

ALTER TABLE letsconnect_privacy.data_requests ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS data_requests_self_or_operator ON letsconnect_privacy.data_requests;
CREATE POLICY data_requests_self_or_operator ON letsconnect_privacy.data_requests
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL));

ALTER TABLE letsconnect_privacy.derived_preferences ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS derived_preferences_self_only ON letsconnect_privacy.derived_preferences;
CREATE POLICY derived_preferences_self_only ON letsconnect_privacy.derived_preferences
  USING (member_id = current_setting('letsconnect.authz_context', true));

GRANT USAGE ON SCHEMA letsconnect_privacy TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA letsconnect_privacy TO letsconnect_app;
GRANT SELECT ON letsconnect_privacy.legal_documents TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_privacy.has_accepted(text, text) TO letsconnect_app;

-- =============================================================================
-- 9. letsconnect_trust_safety — Trust & Safety [FR39-FR41]
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_trust_safety AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_trust_safety.moderation_cases (
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  object_kind          text NOT NULL CHECK (object_kind IN ('listing','opportunity','enquiry','partnership','review')),
  object_id            uuid NOT NULL,                          -- no cross-schema FK (polymorphic)
  subject_member_id    text,
  source               text NOT NULL CHECK (source IN ('report','auto_flag','review_dispute')),
  severity             text NOT NULL DEFAULT 'medium' CHECK (severity IN ('low','medium','high','critical')),
  state                text NOT NULL DEFAULT 'open' CHECK (state IN ('open','in_review','actioned','dismissed','escalated')),
  reporter_count       int NOT NULL DEFAULT 0,
  primary_reason       text,
  distribution_limited boolean NOT NULL DEFAULT false,
  target_due_at        timestamptz NOT NULL,
  action               text CHECK (action IN ('limit','remove','restore','request_verification','suspend','dismiss')),
  action_duration_days int,
  reason_code          text,
  operator_id          text,
  decided_at           timestamptz,
  created_at           timestamptz NOT NULL DEFAULT now(),
  updated_at           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS moderation_cases_open_idx ON letsconnect_trust_safety.moderation_cases (state, severity, target_due_at);
COMMENT ON TABLE letsconnect_trust_safety.moderation_cases IS '[TR039/TR040] Operator-only visibility — neither the reporter nor the reported party (subject_member_id) sees this table directly, only their own letsconnect_trust_safety.reports/appeals row.';

CREATE TABLE IF NOT EXISTS letsconnect_trust_safety.reports (  -- [FR39]
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reporter_id   text NOT NULL,
  case_id       uuid NOT NULL REFERENCES letsconnect_trust_safety.moderation_cases(id) ON DELETE CASCADE,
  object_kind   text NOT NULL,
  object_id     uuid NOT NULL,
  reason        text NOT NULL CHECK (reason IN ('scam','fake','impersonation','harassment','discrimination','spam','stale','privacy','other')),
  evidence_text text CHECK (evidence_text IS NULL OR char_length(evidence_text) <= 1000),
  content_language text CHECK (content_language IN ('en','hi','te')),  -- [TR042 gap]
  evidence_urls text[] NOT NULL DEFAULT '{}' CHECK (cardinality(evidence_urls) <= 3),
  created_at    timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE letsconnect_trust_safety.reports IS '[TR039] reporter_id is never selected by any query surface exposed to the reported party — this table''s RLS admits only the reporter themselves or an operator, structurally.';

CREATE TABLE IF NOT EXISTS letsconnect_trust_safety.appeals (  -- [FR41]
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  case_id       uuid NOT NULL REFERENCES letsconnect_trust_safety.moderation_cases(id) ON DELETE CASCADE,
  member_id     text NOT NULL,
  text          text NOT NULL CHECK (char_length(text) <= 1000),
  content_language text CHECK (content_language IN ('en','hi','te')),  -- [TR042 gap]
  evidence_urls text[] NOT NULL DEFAULT '{}',
  state         text NOT NULL DEFAULT 'open' CHECK (state IN ('open','upheld','overturned','delayed')),
  reviewer_id   text,
  reason_code   text,
  due_at        timestamptz NOT NULL DEFAULT now() + INTERVAL '7 days',
  decided_at    timestamptz,
  created_at    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (case_id, member_id)
);

ALTER TABLE letsconnect_trust_safety.moderation_cases ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS moderation_cases_operator_only ON letsconnect_trust_safety.moderation_cases;
CREATE POLICY moderation_cases_operator_only ON letsconnect_trust_safety.moderation_cases
  USING (letsconnect_identity.is_operator('moderation'));

ALTER TABLE letsconnect_trust_safety.reports ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS reports_reporter_or_operator ON letsconnect_trust_safety.reports;
CREATE POLICY reports_reporter_or_operator ON letsconnect_trust_safety.reports
  USING (reporter_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('moderation'))
  WITH CHECK (reporter_id = current_setting('letsconnect.authz_context', true));

ALTER TABLE letsconnect_trust_safety.appeals ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS appeals_self_or_operator ON letsconnect_trust_safety.appeals;
CREATE POLICY appeals_self_or_operator ON letsconnect_trust_safety.appeals
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('moderation'));

GRANT USAGE ON SCHEMA letsconnect_trust_safety TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA letsconnect_trust_safety TO letsconnect_app;

-- =============================================================================
-- 10. letsconnect_analytics — Analytics [FR45-FR46]
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_analytics AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_analytics.analytics_events (
  id            bigserial PRIMARY KEY,
  member_pseudo text,
  object_id     text,
  surface       text,
  event         text NOT NULL,
  level         text NOT NULL CHECK (level IN ('impression','view','action','attributed_outcome','confirmed_outcome','operational')),
  props         jsonb NOT NULL DEFAULT '{}',
  at            timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS analytics_events_at_idx ON letsconnect_analytics.analytics_events (at);
COMMENT ON TABLE letsconnect_analytics.analytics_events IS '[TR045] member_pseudo, never a raw member id. [TR046] every admin GROUP BY over this table suppresses groups < 10 at the query layer.';

ALTER TABLE letsconnect_analytics.analytics_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS analytics_insert_any ON letsconnect_analytics.analytics_events;
CREATE POLICY analytics_insert_any ON letsconnect_analytics.analytics_events FOR INSERT WITH CHECK (true);
DROP POLICY IF EXISTS analytics_select_operator_only ON letsconnect_analytics.analytics_events;
CREATE POLICY analytics_select_operator_only ON letsconnect_analytics.analytics_events FOR SELECT
  USING (letsconnect_identity.is_operator('analytics'));

GRANT USAGE ON SCHEMA letsconnect_analytics TO letsconnect_app;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA letsconnect_analytics TO letsconnect_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA letsconnect_analytics TO letsconnect_app;

-- =============================================================================
-- 11. letsconnect_integration — Integration Bridges [FR52 + async side of many FRs]
-- Six thin sub-bridges (Search/Notification/Audit/Object Storage/Dashboard-
-- Read/Counsel-Referral), grouped per 07-tech-reqs.md because none owns
-- member-facing business logic. dead_letters/config/counsel_referrals are
-- the component's own named tables; notifications and audit_events are
-- explicit fold-ins (documented in 07a-er-model.md Assumptions, same style
-- as Mangaly's own Notification Bridge correction) because the Notification
-- and Audit sub-bridges each need a durable, pre-forward record.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_integration AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_integration.dead_letters (
  id         bigserial PRIMARY KEY,
  target     text NOT NULL,
  payload    jsonb NOT NULL,
  error      text,
  attempts   int NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- [TR049] letsconnect_app deliberately has NO write grant on this table at all —
-- reinforces, at the DB layer, TR049's "no route writes ranking config
-- weights" separation-of-powers rule; config changes are an owner/admin-
-- tooling operation, never a runtime app write.
CREATE TABLE IF NOT EXISTS letsconnect_integration.config (
  key        text PRIMARY KEY,
  value      jsonb NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS letsconnect_integration.counsel_referrals (  -- [FR52(f)]
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  member_id       text NOT NULL,
  enquiry_id      uuid,                                        -- no cross-schema FK
  problem_summary text NOT NULL,
  consent         boolean NOT NULL,
  created_at      timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE letsconnect_integration.counsel_referrals IS '[FR52(f)] Minimal-payload boundary (member_id, problem_summary, consent only). Self-only visibility — not even operators, per the minimal-payload intent.';

CREATE TABLE IF NOT EXISTS letsconnect_integration.notifications (  -- [FR21, FR52(b)]
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  member_id       text NOT NULL,
  kind            text NOT NULL,
  template_id     text NOT NULL,
  title           text NOT NULL,
  body            text,
  link            text,
  params          jsonb NOT NULL DEFAULT '{}',
  idempotency_key text UNIQUE,
  read_at         timestamptz,
  created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS notifications_member_idx ON letsconnect_integration.notifications (member_id, created_at DESC);

CREATE TABLE IF NOT EXISTS letsconnect_integration.audit_events (  -- [FR52(c)]
  id          bigserial PRIMARY KEY,
  actor_id    text,
  object_kind text NOT NULL,
  object_id   text NOT NULL,
  action      text NOT NULL,
  reason_code text,
  outcome     text NOT NULL DEFAULT 'ok',
  details     jsonb NOT NULL DEFAULT '{}',
  at          timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS audit_events_idx ON letsconnect_integration.audit_events (object_kind, object_id, at DESC);

ALTER TABLE letsconnect_integration.dead_letters ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS dead_letters_operator_only ON letsconnect_integration.dead_letters;
CREATE POLICY dead_letters_operator_only ON letsconnect_integration.dead_letters
  USING (letsconnect_identity.is_operator(NULL));

ALTER TABLE letsconnect_integration.counsel_referrals ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS counsel_referrals_self_only ON letsconnect_integration.counsel_referrals;
CREATE POLICY counsel_referrals_self_only ON letsconnect_integration.counsel_referrals
  USING (member_id = current_setting('letsconnect.authz_context', true));

ALTER TABLE letsconnect_integration.notifications ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS notifications_self_or_operator ON letsconnect_integration.notifications;
CREATE POLICY notifications_self_or_operator ON letsconnect_integration.notifications
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL));

ALTER TABLE letsconnect_integration.audit_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS audit_insert_any ON letsconnect_integration.audit_events;
CREATE POLICY audit_insert_any ON letsconnect_integration.audit_events FOR INSERT WITH CHECK (true);
DROP POLICY IF EXISTS audit_select_operator_only ON letsconnect_integration.audit_events;
CREATE POLICY audit_select_operator_only ON letsconnect_integration.audit_events FOR SELECT
  USING (letsconnect_identity.is_operator(NULL));

GRANT USAGE ON SCHEMA letsconnect_integration TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE ON letsconnect_integration.dead_letters, letsconnect_integration.counsel_referrals, letsconnect_integration.notifications, letsconnect_integration.audit_events TO letsconnect_app;
GRANT SELECT ON letsconnect_integration.config TO letsconnect_app;  -- no INSERT/UPDATE/DELETE — see table comment above
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA letsconnect_integration TO letsconnect_app;

-- =============================================================================
-- 12. letsconnect_platform — shared cross-cutting infrastructure
-- [MODULE-ARCHITECTURE-STANDARD §4b/§4c, Cross-cutting §1/§2 of 07-tech-reqs.md]
-- Not a business-logic component's schema — same infrastructure class as the
-- in-process event bus, given its own schema only because this state must
-- persist across restarts/instances.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS letsconnect_platform AUTHORIZATION letsconnect_owner;

-- [Cross-cutting §1 gap] shared idempotency-key store for TR022, TR025,
-- TR027, TR030/033/035, TR039 — rather than a one-off column per table (the
-- pattern payment_orders/notifications already use ad hoc, which is fine to
-- keep as-is for those two per 07-tech-reqs.md's own note).
CREATE TABLE IF NOT EXISTS letsconnect_platform.idempotency_key (
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  idempotency_key   text NOT NULL,
  endpoint          text NOT NULL,
  member_id         text NOT NULL,
  request_hash      text NOT NULL,
  status_code       int,
  response_snapshot jsonb,
  created_at        timestamptz NOT NULL DEFAULT now(),
  expires_at        timestamptz NOT NULL DEFAULT (now() + interval '7 days'),
  -- Account-scoped, NOT global: the key is client-generated, so a global
  -- (key, endpoint) namespace would let one member's colliding/replayed key
  -- return another member's cached response_snapshot (same reasoning as
  -- Mangaly's SP102).
  CONSTRAINT idempotency_key_member_scope UNIQUE (member_id, idempotency_key, endpoint)
);
CREATE INDEX IF NOT EXISTS idx_idempotency_expiry ON letsconnect_platform.idempotency_key (expires_at);

ALTER TABLE letsconnect_platform.idempotency_key ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS idempotency_key_self ON letsconnect_platform.idempotency_key;
CREATE POLICY idempotency_key_self ON letsconnect_platform.idempotency_key
  USING (member_id = current_setting('letsconnect.authz_context', true))
  WITH CHECK (member_id = current_setting('letsconnect.authz_context', true));

-- [Cross-cutting §2 gap] one shared, DB-backed rolling-window counter — used
-- by TR021 (notification fatigue cap), TR022 (enquiries/day), TR039 (reports/day).
-- The 10-pending-partnership-request cap (TR025) correctly stays a plain
-- COUNT(*) query against letsconnect_enquiries.partnership_requests — a cap on
-- concurrently-open records is the wrong shape for a rolling window.
CREATE TABLE IF NOT EXISTS letsconnect_platform.rate_limit_counter (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  rate_limit_key  text NOT NULL,        -- e.g. 'enquiry:{sender_id}:day', 'report:{reporter_id}:day', 'notify:{member_id}:day'
  window_start    timestamptz NOT NULL,
  window_seconds  int NOT NULL,
  hit_count       int NOT NULL DEFAULT 1,
  limit_max       int NOT NULL,
  UNIQUE (rate_limit_key, window_start)
);
CREATE INDEX IF NOT EXISTS idx_rate_limit_key ON letsconnect_platform.rate_limit_counter (rate_limit_key);

-- [Cross-cutting §2(a)] "one check_and_increment(key, window_seconds, limit)
-- function every rate-limited endpoint calls" — named literally in
-- 07-tech-reqs.md; this is that function. Returns true if the call is
-- allowed (and increments), false if the limit is already reached.
CREATE OR REPLACE FUNCTION letsconnect_platform.check_and_increment(p_key text, p_window_seconds int, p_limit int)
RETURNS boolean
LANGUAGE plpgsql
AS $$
DECLARE
  v_window_start timestamptz := to_timestamp(floor(extract(epoch FROM now()) / p_window_seconds) * p_window_seconds);
  v_count int;
BEGIN
  INSERT INTO letsconnect_platform.rate_limit_counter (rate_limit_key, window_start, window_seconds, hit_count, limit_max)
  VALUES (p_key, v_window_start, p_window_seconds, 1, p_limit)
  ON CONFLICT (rate_limit_key, window_start) DO UPDATE SET hit_count = letsconnect_platform.rate_limit_counter.hit_count + 1
  RETURNING hit_count INTO v_count;
  RETURN v_count <= p_limit;
END;
$$;

-- [Cross-cutting] shared Haversine distance helper (FR15 radius filter, FR19
-- location fit) — pure infrastructure, not owned by one business component.
CREATE OR REPLACE FUNCTION letsconnect_platform.distance_km(lat1 double precision, lng1 double precision, lat2 double precision, lng2 double precision)
RETURNS double precision AS $$
  SELECT CASE WHEN lat1 IS NULL OR lng1 IS NULL OR lat2 IS NULL OR lng2 IS NULL THEN NULL ELSE
    2 * 6371 * asin(sqrt(
      power(sin(radians(lat2 - lat1) / 2), 2) +
      cos(radians(lat1)) * cos(radians(lat2)) * power(sin(radians(lng2 - lng1) / 2), 2)))
  END
$$ LANGUAGE sql IMMUTABLE;

GRANT USAGE ON SCHEMA letsconnect_platform TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA letsconnect_platform TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_platform.check_and_increment(text, int, int) TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_platform.distance_km(double precision, double precision, double precision, double precision) TO letsconnect_app;

-- =============================================================================
-- 13. letsconnect_contracts — Contracts & milestone payments [Workstream D, migration 021]
-- =============================================================================
-- A client (who pays) and a provider (who does the work) turn an accepted
-- enquiry into a contract: fixed-price with milestones, or hourly with weekly
-- timesheets (each approved week becomes one auto-released milestone).
-- Money is recorded in contract_ledger (held / released / refunded / fee) —
-- ledger facts, NOT escrow or payouts, until BLOCKER-01 (no merchant account)
-- is resolved. Payment success reaches a milestone through the trigger
-- `payment_orders_contract_milestone` on letsconnect_payments.payment_orders (see
-- migration 021 for the trigger function, notify_party() and the reviews
-- issue_invites() extension that qualifies a completed contract's enquiry).
CREATE SCHEMA IF NOT EXISTS letsconnect_contracts AUTHORIZATION letsconnect_owner;

CREATE TABLE IF NOT EXISTS letsconnect_contracts.contracts (
  id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  opportunity_id      uuid,                                   -- no cross-schema FK
  enquiry_id          uuid NOT NULL,                          -- no cross-schema FK
  client_member_id    text NOT NULL,
  provider_member_id  text NOT NULL,
  provider_listing_id uuid,                                   -- no cross-schema FK; NULL for a hired applicant without a listing
  title               text NOT NULL CHECK (char_length(title) BETWEEN 3 AND 140),
  description         text CHECK (description IS NULL OR char_length(description) <= 2000),
  kind                text NOT NULL CHECK (kind IN ('fixed','hourly')),
  currency            text NOT NULL DEFAULT 'INR' CHECK (currency = 'INR'),
  total_paise         bigint NOT NULL CHECK (total_paise > 0),  -- fixed: sum of milestones; hourly: budget ceiling
  hourly_rate_paise   bigint CHECK (hourly_rate_paise IS NULL OR hourly_rate_paise > 0),
  weekly_hours_cap    numeric(5,2) CHECK (weekly_hours_cap IS NULL OR (weekly_hours_cap > 0 AND weekly_hours_cap <= 168)),
  platform_fee_bps    int NOT NULL DEFAULT 0 CHECK (platform_fee_bps BETWEEN 0 AND 10000),  -- CONTRACT_PLATFORM_FEE_BPS at creation
  state               text NOT NULL DEFAULT 'draft' CHECK (state IN ('draft','proposed','active','completed','cancelled','disputed')),
  proposed_at         timestamptz,
  accepted_at         timestamptz,
  completed_at        timestamptz,
  cancelled_at        timestamptz,
  cancelled_by        text,
  cancel_reason       text CHECK (cancel_reason IS NULL OR char_length(cancel_reason) <= 500),
  created_at          timestamptz NOT NULL DEFAULT now(),
  updated_at          timestamptz NOT NULL DEFAULT now(),
  CHECK (client_member_id <> provider_member_id),
  CHECK (kind = 'fixed' OR (hourly_rate_paise IS NOT NULL AND weekly_hours_cap IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS contracts_client_idx ON letsconnect_contracts.contracts (client_member_id, created_at DESC);
CREATE INDEX IF NOT EXISTS contracts_provider_idx ON letsconnect_contracts.contracts (provider_member_id, created_at DESC);
CREATE UNIQUE INDEX IF NOT EXISTS contracts_one_live_per_enquiry
  ON letsconnect_contracts.contracts (enquiry_id) WHERE state IN ('draft','proposed','active','disputed');

CREATE TABLE IF NOT EXISTS letsconnect_contracts.contract_milestones (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id      uuid NOT NULL REFERENCES letsconnect_contracts.contracts(id) ON DELETE CASCADE,
  title            text NOT NULL CHECK (char_length(title) BETWEEN 2 AND 140),
  description      text CHECK (description IS NULL OR char_length(description) <= 2000),
  amount_paise     bigint NOT NULL CHECK (amount_paise > 0),
  due_date         date,
  sort             int NOT NULL DEFAULT 0,
  state            text NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','funded','submitted','approved','released','rejected','refunded')),
  funded_order_id  uuid,                                      -- -> letsconnect_payments.payment_orders.id (no cross-schema FK)
  checkout_url     text,                                      -- the open checkout for funded_order_id, until it is paid or fails
  funded_at        timestamptz,
  submitted_at     timestamptz,
  submission_note  text CHECK (submission_note IS NULL OR char_length(submission_note) <= 1000),
  approved_at      timestamptz,
  released_at      timestamptz,
  rejected_at      timestamptz,
  reject_note      text CHECK (reject_note IS NULL OR char_length(reject_note) <= 1000),
  auto_release_at  timestamptz,                               -- submitted_at + CONTRACT_AUTO_RELEASE_DAYS (14)
  auto_approve     boolean NOT NULL DEFAULT false,            -- timesheet-backed milestone: released the moment it is funded
  pending_notice   jsonb,                                     -- pre-rendered en/hi/te texts for the notification the payment trigger sends
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS contract_milestones_contract_idx ON letsconnect_contracts.contract_milestones (contract_id, sort, created_at);
CREATE INDEX IF NOT EXISTS contract_milestones_auto_release_idx ON letsconnect_contracts.contract_milestones (auto_release_at) WHERE state = 'submitted';

CREATE TABLE IF NOT EXISTS letsconnect_contracts.contract_ledger (
  id               bigserial PRIMARY KEY,
  contract_id      uuid NOT NULL REFERENCES letsconnect_contracts.contracts(id) ON DELETE CASCADE,
  milestone_id     uuid REFERENCES letsconnect_contracts.contract_milestones(id) ON DELETE SET NULL,
  entry            text NOT NULL CHECK (entry IN ('held','released','refunded','fee')),
  amount_paise     bigint NOT NULL CHECK (amount_paise >= 0),
  payment_order_id uuid,                                      -- -> letsconnect_payments.payment_orders.id (no cross-schema FK)
  note             text,
  created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS contract_ledger_contract_idx ON letsconnect_contracts.contract_ledger (contract_id, created_at);

CREATE TABLE IF NOT EXISTS letsconnect_contracts.contract_events (  -- audit timeline
  id               bigserial PRIMARY KEY,
  contract_id      uuid NOT NULL REFERENCES letsconnect_contracts.contracts(id) ON DELETE CASCADE,
  milestone_id     uuid,
  actor_member_id  text,                                      -- NULL for the system (payment trigger, scheduled pass)
  type             text NOT NULL,
  data             jsonb NOT NULL DEFAULT '{}',
  created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS contract_events_contract_idx ON letsconnect_contracts.contract_events (contract_id, id);

CREATE TABLE IF NOT EXISTS letsconnect_contracts.contract_disputes (  -- in-product mediation, no arbitration
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id      uuid NOT NULL REFERENCES letsconnect_contracts.contracts(id) ON DELETE CASCADE,
  milestone_id     uuid REFERENCES letsconnect_contracts.contract_milestones(id) ON DELETE SET NULL,
  opened_by        text NOT NULL,
  reason           text NOT NULL CHECK (char_length(reason) BETWEEN 10 AND 2000),
  state            text NOT NULL DEFAULT 'open' CHECK (state IN ('open','resolved_client','resolved_provider','closed')),
  notes            text CHECK (notes IS NULL OR char_length(notes) <= 2000),
  resolved_by      text,
  resolved_at      timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS contract_disputes_contract_idx ON letsconnect_contracts.contract_disputes (contract_id, created_at DESC);
CREATE INDEX IF NOT EXISTS contract_disputes_open_idx ON letsconnect_contracts.contract_disputes (created_at) WHERE state = 'open';

CREATE TABLE IF NOT EXISTS letsconnect_contracts.timesheets (  -- hourly contracts, one row per ISO week
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id      uuid NOT NULL REFERENCES letsconnect_contracts.contracts(id) ON DELETE CASCADE,
  week_start       date NOT NULL CHECK (extract(isodow FROM week_start) = 1),   -- Monday
  hours            numeric(5,2) NOT NULL CHECK (hours > 0 AND hours <= 168),
  note             text CHECK (note IS NULL OR char_length(note) <= 1000),
  state            text NOT NULL DEFAULT 'submitted' CHECK (state IN ('submitted','approved','paid','rejected')),
  reject_note      text CHECK (reject_note IS NULL OR char_length(reject_note) <= 1000),
  milestone_id     uuid REFERENCES letsconnect_contracts.contract_milestones(id) ON DELETE SET NULL,
  submitted_at     timestamptz NOT NULL DEFAULT now(),
  approved_at      timestamptz,
  paid_at          timestamptz,
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now(),
  UNIQUE (contract_id, week_start)
);

-- RLS: the two parties, moderation operators, and the background pass
-- (letsconnect.service_role = 'dispatcher'); child tables inherit through is_party().
CREATE OR REPLACE FUNCTION letsconnect_contracts.is_party(p_contract_id uuid)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_contracts, pg_temp AS $$
  SELECT EXISTS (
    SELECT 1 FROM letsconnect_contracts.contracts c
     WHERE c.id = p_contract_id
       AND current_setting('letsconnect.authz_context', true) IN (c.client_member_id, c.provider_member_id))
    OR letsconnect_identity.is_operator('moderation')
    OR coalesce(current_setting('letsconnect.service_role', true), '') = 'dispatcher';
$$;

ALTER TABLE letsconnect_contracts.contracts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contracts_parties ON letsconnect_contracts.contracts;
CREATE POLICY contracts_parties ON letsconnect_contracts.contracts
  USING (client_member_id = current_setting('letsconnect.authz_context', true)
      OR provider_member_id = current_setting('letsconnect.authz_context', true)
      OR letsconnect_identity.is_operator('moderation')
      OR coalesce(current_setting('letsconnect.service_role', true), '') = 'dispatcher')
  WITH CHECK (client_member_id = current_setting('letsconnect.authz_context', true)
      OR provider_member_id = current_setting('letsconnect.authz_context', true)
      OR letsconnect_identity.is_operator('moderation')
      OR coalesce(current_setting('letsconnect.service_role', true), '') = 'dispatcher');

ALTER TABLE letsconnect_contracts.contract_milestones ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contract_milestones_parties ON letsconnect_contracts.contract_milestones;
CREATE POLICY contract_milestones_parties ON letsconnect_contracts.contract_milestones
  USING (letsconnect_contracts.is_party(contract_id)) WITH CHECK (letsconnect_contracts.is_party(contract_id));
ALTER TABLE letsconnect_contracts.contract_ledger ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contract_ledger_parties ON letsconnect_contracts.contract_ledger;
CREATE POLICY contract_ledger_parties ON letsconnect_contracts.contract_ledger
  USING (letsconnect_contracts.is_party(contract_id)) WITH CHECK (letsconnect_contracts.is_party(contract_id));
ALTER TABLE letsconnect_contracts.contract_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contract_events_parties ON letsconnect_contracts.contract_events;
CREATE POLICY contract_events_parties ON letsconnect_contracts.contract_events
  USING (letsconnect_contracts.is_party(contract_id)) WITH CHECK (letsconnect_contracts.is_party(contract_id));
ALTER TABLE letsconnect_contracts.contract_disputes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contract_disputes_parties ON letsconnect_contracts.contract_disputes;
CREATE POLICY contract_disputes_parties ON letsconnect_contracts.contract_disputes
  USING (letsconnect_contracts.is_party(contract_id)) WITH CHECK (letsconnect_contracts.is_party(contract_id));
ALTER TABLE letsconnect_contracts.timesheets ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS timesheets_parties ON letsconnect_contracts.timesheets;
CREATE POLICY timesheets_parties ON letsconnect_contracts.timesheets
  USING (letsconnect_contracts.is_party(contract_id)) WITH CHECK (letsconnect_contracts.is_party(contract_id));

GRANT USAGE ON SCHEMA letsconnect_contracts TO letsconnect_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA letsconnect_contracts TO letsconnect_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA letsconnect_contracts TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_contracts.is_party(uuid) TO letsconnect_app;

-- =============================================================================
-- 14. Contact control, seeker protection, count badges, service packages,
--     saved searches [Backend workstream B, migration 019]
-- Same statements as migrations/019-contact-trust-discovery.sql (idempotent).
-- =============================================================================
--   TR018, TR019, TR021, TR024, TR028, TR039, TR040, SP019, SP024, SP040

-- ---------------------------------------------------------------------------
-- 1. Contact preferences
-- ---------------------------------------------------------------------------
ALTER TABLE letsconnect_identity.members
  ADD COLUMN IF NOT EXISTS call_hours_start   time,
  ADD COLUMN IF NOT EXISTS call_hours_end     time,
  ADD COLUMN IF NOT EXISTS call_days          text[] NOT NULL DEFAULT '{}'
    CHECK (call_days <@ ARRAY['mon','tue','wed','thu','fri','sat','sun']::text[]),
  ADD COLUMN IF NOT EXISTS max_calls_per_day  int CHECK (max_calls_per_day IS NULL OR max_calls_per_day BETWEEN 1 AND 500),
  ADD COLUMN IF NOT EXISTS calls_from         text NOT NULL DEFAULT 'anyone' CHECK (calls_from IN ('anyone','matching_only')),
  ADD COLUMN IF NOT EXISTS whatsapp_ok        boolean NOT NULL DEFAULT true,
  ADD COLUMN IF NOT EXISTS call_ok            boolean NOT NULL DEFAULT true,
  ADD COLUMN IF NOT EXISTS badges             jsonb NOT NULL DEFAULT '[]',
  ADD COLUMN IF NOT EXISTS badges_computed_at timestamptz;
COMMENT ON COLUMN letsconnect_identity.members.call_days IS '[IMP-B] Empty array = every day. Values mon..sun.';
COMMENT ON COLUMN letsconnect_identity.members.max_calls_per_day IS '[IMP-B] NULL = unlimited. Counted from letsconnect_enquiries.contact_attempts per IST day.';
COMMENT ON COLUMN letsconnect_identity.members.badges IS '[IMP-B/FR28] On-read cache of count-based badges: [{key, earned_at}]. Recomputed when badges_computed_at is older than the configured max age.';

-- Listing-level overrides: NULL means "use the owner''s member setting".
ALTER TABLE letsconnect_listings.listings
  ADD COLUMN IF NOT EXISTS call_hours_start  time,
  ADD COLUMN IF NOT EXISTS call_hours_end    time,
  ADD COLUMN IF NOT EXISTS call_days         text[]
    CHECK (call_days IS NULL OR call_days <@ ARRAY['mon','tue','wed','thu','fri','sat','sun']::text[]),
  ADD COLUMN IF NOT EXISTS max_calls_per_day int CHECK (max_calls_per_day IS NULL OR max_calls_per_day BETWEEN 1 AND 500),
  ADD COLUMN IF NOT EXISTS calls_from        text CHECK (calls_from IS NULL OR calls_from IN ('anyone','matching_only')),
  ADD COLUMN IF NOT EXISTS whatsapp_ok       boolean,
  ADD COLUMN IF NOT EXISTS call_ok           boolean;

-- Another member's row is RLS-private; the callee's preferences are the
-- one thing a caller needs from it, so this returns exactly those columns.
CREATE OR REPLACE FUNCTION letsconnect_identity.contact_preferences_for(p_member_id text)
RETURNS TABLE(member_id text, call_hours_start time, call_hours_end time, call_days text[],
              max_calls_per_day int, calls_from text, whatsapp_ok boolean, call_ok boolean,
              capabilities text[], language text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_identity, pg_temp AS $$
  SELECT m.id, m.call_hours_start, m.call_hours_end, m.call_days, m.max_calls_per_day,
         m.calls_from, m.whatsapp_ok, m.call_ok, m.capabilities, m.language
    FROM letsconnect_identity.members m
   WHERE m.id = p_member_id AND NOT m.anonymized AND m.deleted_at IS NULL
   LIMIT 1;
$$;
REVOKE ALL ON FUNCTION letsconnect_identity.contact_preferences_for(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_identity.contact_preferences_for(text) TO letsconnect_app;

CREATE TABLE IF NOT EXISTS letsconnect_enquiries.contact_attempts (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  enquiry_id  uuid NOT NULL REFERENCES letsconnect_enquiries.enquiries(id) ON DELETE CASCADE,
  caller_id   text NOT NULL,
  callee_id   text NOT NULL,
  channel     text NOT NULL CHECK (channel IN ('call','whatsapp')),
  at          timestamptz NOT NULL DEFAULT now(),
  CHECK (caller_id <> callee_id)
);
CREATE INDEX IF NOT EXISTS contact_attempts_callee_idx ON letsconnect_enquiries.contact_attempts (callee_id, at DESC);
CREATE INDEX IF NOT EXISTS contact_attempts_enquiry_idx ON letsconnect_enquiries.contact_attempts (enquiry_id, at DESC);
COMMENT ON TABLE letsconnect_enquiries.contact_attempts IS '[IMP-B/FR24] Who tapped call/WhatsApp to whom, from which accepted enquiry, when. No phone numbers. Both parties read; only the caller writes.';

ALTER TABLE letsconnect_enquiries.contact_attempts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contact_attempts_parties ON letsconnect_enquiries.contact_attempts;
CREATE POLICY contact_attempts_parties ON letsconnect_enquiries.contact_attempts
  USING (caller_id = current_setting('letsconnect.authz_context', true)
      OR callee_id = current_setting('letsconnect.authz_context', true)
      OR letsconnect_identity.is_operator('moderation'))
  WITH CHECK (caller_id = current_setting('letsconnect.authz_context', true));
GRANT SELECT, INSERT ON letsconnect_enquiries.contact_attempts TO letsconnect_app;

-- The daily cap counts every caller''s attempts to one callee, which a
-- single caller cannot see under the policy above. Count only, per IST day.
CREATE OR REPLACE FUNCTION letsconnect_enquiries.contact_attempts_today(p_callee text, p_channel text, p_offset_minutes int)
RETURNS int
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_enquiries, pg_temp AS $$
  SELECT count(*)::int
    FROM letsconnect_enquiries.contact_attempts a
   WHERE a.callee_id = p_callee
     AND (p_channel IS NULL OR a.channel = p_channel)
     AND (a.at + make_interval(mins => p_offset_minutes))::date = (now() + make_interval(mins => p_offset_minutes))::date;
$$;
REVOKE ALL ON FUNCTION letsconnect_enquiries.contact_attempts_today(text, text, int) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_enquiries.contact_attempts_today(text, text, int) TO letsconnect_app;

-- ---------------------------------------------------------------------------
-- 2. Seeker protection: report reason 'asked_for_money', two-report pause
-- ---------------------------------------------------------------------------
ALTER TABLE letsconnect_trust_safety.reports DROP CONSTRAINT IF EXISTS reports_reason_check;
ALTER TABLE letsconnect_trust_safety.reports ADD CONSTRAINT reports_reason_check
  CHECK (reason IN ('scam','fake','impersonation','harassment','discrimination','spam','stale','privacy','other','asked_for_money'));

-- Replaces 004''s version (fix-forward): 'asked_for_money' opens the case at
-- Medium so ONE report never limits a post by itself; the second
-- independent report (below) is what pauses it and raises it to High.
CREATE OR REPLACE FUNCTION letsconnect_trust_safety.severity_for_reason(p_reason text)
RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE WHEN p_reason IN ('scam','impersonation','harassment','discrimination') THEN 'high'
              WHEN p_reason IN ('fake','privacy','asked_for_money') THEN 'medium' ELSE 'low' END;
$$;

-- Called by the reporter''s own request right after file_report(). Counts
-- DISTINCT reporters with reason 'asked_for_money' on the open case for
-- this opportunity; at p_threshold or more it pauses the opportunity
-- (state_reason 'seeker_charge_reports'), raises the case to High with
-- distribution limited, and tells the poster in their own language
-- (p_texts = {"en": {"title","body"}, "hi": ..., "te": ...}). Idempotent:
-- an already-paused post is left as it is.
CREATE OR REPLACE FUNCTION letsconnect_trust_safety.apply_seeker_charge_reports(
  p_opportunity_id uuid, p_threshold int, p_texts jsonb
) RETURNS TABLE(reporters int, paused boolean, case_id uuid)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = letsconnect_trust_safety, pg_temp AS $$
DECLARE
  v_case uuid;
  v_poster text;
  v_state text;
  v_title text;
  v_n int := 0;
  v_paused boolean := false;
  v_lang text;
BEGIN
  SELECT c.id INTO v_case FROM letsconnect_trust_safety.moderation_cases c
   WHERE c.object_kind = 'opportunity' AND c.object_id = p_opportunity_id AND c.state IN ('open','in_review','escalated')
   ORDER BY c.created_at LIMIT 1;
  IF v_case IS NULL THEN RETURN QUERY SELECT 0, false, NULL::uuid; RETURN; END IF;

  SELECT count(DISTINCT r.reporter_id)::int INTO v_n FROM letsconnect_trust_safety.reports r
   WHERE r.case_id = v_case AND r.reason = 'asked_for_money';

  IF v_n >= p_threshold THEN
    SELECT o.poster_id, o.state, o.title INTO v_poster, v_state, v_title
      FROM letsconnect_opportunities.opportunities o WHERE o.id = p_opportunity_id FOR UPDATE;
    IF v_state IN ('active','stale') THEN
      UPDATE letsconnect_opportunities.opportunities
         SET state = 'paused', state_reason = 'seeker_charge_reports', distribution_limited = true, updated_at = now()
       WHERE id = p_opportunity_id;
      v_paused := true;
      SELECT m.language INTO v_lang FROM letsconnect_identity.members m WHERE m.id = v_poster;
      v_lang := coalesce(v_lang, 'en');
      INSERT INTO letsconnect_integration.notifications (member_id, kind, template_id, title, body, link, params, idempotency_key)
      VALUES (v_poster, 'opportunityPausedSeekerCharge', 'opportunityPausedSeekerCharge',
              coalesce(p_texts -> v_lang ->> 'title', p_texts -> 'en' ->> 'title'),
              coalesce(p_texts -> v_lang ->> 'body', p_texts -> 'en' ->> 'body'),
              '/opportunities/' || p_opportunity_id::text,
              jsonb_build_object('opportunity_id', p_opportunity_id, 'case_id', v_case),
              'seeker_charge_paused:' || p_opportunity_id::text)
      ON CONFLICT (idempotency_key) DO NOTHING;
    END IF;
    UPDATE letsconnect_trust_safety.moderation_cases c
       SET severity = CASE WHEN c.severity = 'critical' THEN c.severity ELSE 'high' END,
           distribution_limited = true,
           primary_reason = 'asked_for_money',
           target_due_at = LEAST(c.target_due_at, now() + letsconnect_trust_safety.target_interval('high')),
           updated_at = now()
     WHERE c.id = v_case;
  END IF;
  RETURN QUERY SELECT v_n, v_paused, v_case;
END;
$$;
REVOKE ALL ON FUNCTION letsconnect_trust_safety.apply_seeker_charge_reports(uuid, int, jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_trust_safety.apply_seeker_charge_reports(uuid, int, jsonb) TO letsconnect_app;

-- ---------------------------------------------------------------------------
-- 3. Count-based badges
-- ---------------------------------------------------------------------------
-- The raw counts behind every badge, for a batch of members. Reviews are the
-- revealed, published ones (the same rule reputation_for_listings uses);
-- "hires" are enquiries the member answered that reached resolved/closed;
-- response time is the 180-day median of first replies.
CREATE OR REPLACE FUNCTION letsconnect_identity.badge_inputs(p_ids text[])
RETURNS TABLE(member_id text, member_since timestamptz, verified_business boolean,
              reviews int, recommends int, repeat_hirers int, answered int, median_minutes int)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_identity, pg_temp AS $$
  WITH vis AS (
    SELECT r.subject_member_id, r.recommend
      FROM letsconnect_reviews.reviews r
     WHERE r.subject_member_id = ANY (p_ids) AND r.state = 'published'
       AND letsconnect_reviews.is_revealed(r.interaction_kind, r.interaction_id, r.subject_member_id)
  ), answered AS (
    SELECT e.provider_id, count(*)::int AS n,
           (percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM e.first_reply_at - e.created_at)) / 60)::int AS med
      FROM letsconnect_enquiries.enquiries e
     WHERE e.provider_id = ANY (p_ids) AND e.first_reply_at IS NOT NULL AND e.created_at > now() - interval '180 days'
     GROUP BY e.provider_id
  ), hirers AS (
    SELECT h.provider_id, count(*)::int AS n FROM (
      SELECT e.provider_id, e.sender_id FROM letsconnect_enquiries.enquiries e
       WHERE e.provider_id = ANY (p_ids) AND e.state IN ('resolved','closed')
       GROUP BY e.provider_id, e.sender_id HAVING count(*) >= 2
    ) h GROUP BY h.provider_id
  )
  SELECT m.id, m.created_at,
         EXISTS (SELECT 1 FROM letsconnect_listings.listings l WHERE l.owner_id = m.id AND l.state = 'active_verified'),
         (SELECT count(*)::int FROM vis v WHERE v.subject_member_id = m.id),
         (SELECT count(*)::int FROM vis v WHERE v.subject_member_id = m.id AND v.recommend),
         coalesce((SELECT h.n FROM hirers h WHERE h.provider_id = m.id), 0),
         coalesce((SELECT a.n FROM answered a WHERE a.provider_id = m.id), 0),
         (SELECT a.med FROM answered a WHERE a.provider_id = m.id)
    FROM letsconnect_identity.members m
   WHERE m.id = ANY (p_ids) AND NOT m.anonymized AND m.deleted_at IS NULL;
$$;
REVOKE ALL ON FUNCTION letsconnect_identity.badge_inputs(text[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_identity.badge_inputs(text[]) TO letsconnect_app;

-- The cache read: badges plus whether they are still fresh.
CREATE OR REPLACE FUNCTION letsconnect_identity.member_badges(p_ids text[], p_max_age_seconds int)
RETURNS TABLE(member_id text, badges jsonb, computed_at timestamptz, fresh boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_identity, pg_temp AS $$
  SELECT m.id, m.badges, m.badges_computed_at,
         m.badges_computed_at IS NOT NULL AND m.badges_computed_at > now() - make_interval(secs => p_max_age_seconds)
    FROM letsconnect_identity.members m
   WHERE m.id = ANY (p_ids) AND NOT m.anonymized AND m.deleted_at IS NULL;
$$;
REVOKE ALL ON FUNCTION letsconnect_identity.member_badges(text[], int) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_identity.member_badges(text[], int) TO letsconnect_app;

-- The cache write. Only known keys, each with an earned_at, nothing else.
CREATE OR REPLACE FUNCTION letsconnect_identity.store_badges(p_member_id text, p_badges jsonb)
RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = letsconnect_identity, pg_temp AS $$
BEGIN
  IF jsonb_typeof(p_badges) <> 'array' THEN RAISE EXCEPTION 'badges_not_array'; END IF;
  IF EXISTS (
    SELECT 1 FROM jsonb_array_elements(p_badges) b
     WHERE NOT (b ? 'key') OR NOT (b ? 'earned_at')
        OR NOT (b->>'key' = ANY (ARRAY['responds_fast','reliable','rising','top_recommended','verified_business','repeat_hires']))
  ) THEN RAISE EXCEPTION 'unknown_badge'; END IF;
  UPDATE letsconnect_identity.members SET badges = p_badges, badges_computed_at = now() WHERE id = p_member_id;
END;
$$;
REVOKE ALL ON FUNCTION letsconnect_identity.store_badges(text, jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_identity.store_badges(text, jsonb) TO letsconnect_app;

-- ---------------------------------------------------------------------------
-- 4. Tiered service packages
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS letsconnect_listings.listing_packages (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id     uuid NOT NULL REFERENCES letsconnect_listings.listings(id) ON DELETE CASCADE,
  tier           text NOT NULL CHECK (tier IN ('basic','standard','premium')),
  name           text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 80),
  name_hi        text,
  name_te        text,
  description    text CHECK (description IS NULL OR char_length(description) <= 600),
  description_hi text,
  description_te text,
  price_paise    bigint NOT NULL CHECK (price_paise >= 0),
  delivery_days  int CHECK (delivery_days IS NULL OR delivery_days BETWEEN 0 AND 365),
  revisions      int CHECK (revisions IS NULL OR revisions BETWEEN 0 AND 99),
  includes       text[] NOT NULL DEFAULT '{}' CHECK (cardinality(includes) <= 12),
  sort           smallint NOT NULL DEFAULT 0,
  created_at     timestamptz NOT NULL DEFAULT now(),
  updated_at     timestamptz NOT NULL DEFAULT now(),
  UNIQUE (listing_id, tier)                     -- at most one of each tier, so at most 3 per listing
);
CREATE INDEX IF NOT EXISTS listing_packages_listing_idx ON letsconnect_listings.listing_packages (listing_id, sort);
COMMENT ON TABLE letsconnect_listings.listing_packages IS '[IMP-B] Up to three priced tiers per listing (Fiverr/Upwork project-catalog style). Localizable text stored as given plus optional _hi/_te.';

ALTER TABLE letsconnect_listings.listing_packages ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS listing_packages_visibility ON letsconnect_listings.listing_packages;
CREATE POLICY listing_packages_visibility ON letsconnect_listings.listing_packages
  USING (EXISTS (SELECT 1 FROM letsconnect_listings.listings l WHERE l.id = listing_packages.listing_id
                   AND (l.state IN ('active_unverified','active_verified')
                        OR l.owner_id = current_setting('letsconnect.authz_context', true)
                        OR letsconnect_identity.is_operator('content'))))
  WITH CHECK (EXISTS (SELECT 1 FROM letsconnect_listings.listings l WHERE l.id = listing_packages.listing_id
                        AND l.owner_id = current_setting('letsconnect.authz_context', true)));
GRANT SELECT, INSERT, UPDATE, DELETE ON letsconnect_listings.listing_packages TO letsconnect_app;

-- Enquiry sub_choice values (documented, no CHECK): existing free-text values
-- stay valid; 'request_package' is the new value a package request uses,
-- together with the package it refers to.
ALTER TABLE letsconnect_enquiries.enquiries ADD COLUMN IF NOT EXISTS package_id uuid;
COMMENT ON COLUMN letsconnect_enquiries.enquiries.package_id IS '[IMP-B] letsconnect_listings.listing_packages(id), no cross-schema FK. Set when sub_choice = ''request_package''.';

-- ---------------------------------------------------------------------------
-- 5. Saved searches
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS letsconnect_opportunities.saved_searches (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  member_id       text NOT NULL,
  query           text NOT NULL DEFAULT '' CHECK (char_length(query) <= 200),
  filters         jsonb NOT NULL DEFAULT '{}',
  alert           boolean NOT NULL DEFAULT false,
  last_alerted_at timestamptz,
  created_at      timestamptz NOT NULL DEFAULT now(),
  updated_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS saved_searches_member_idx ON letsconnect_opportunities.saved_searches (member_id, created_at DESC);
CREATE INDEX IF NOT EXISTS saved_searches_alert_idx ON letsconnect_opportunities.saved_searches (alert) WHERE alert;
COMMENT ON TABLE letsconnect_opportunities.saved_searches IS '[IMP-B/FR21] A member''s saved opportunity searches; alert=true lets the strong-match pass notify on new matches under the same daily cap.';

ALTER TABLE letsconnect_opportunities.saved_searches ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS saved_searches_self ON letsconnect_opportunities.saved_searches;
-- The alert pass runs as the dispatcher (operator context) and must be able
-- to stamp last_alerted_at on a member's row; nothing else may write another
-- member's saved searches.
CREATE POLICY saved_searches_self ON letsconnect_opportunities.saved_searches
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator(NULL))
  WITH CHECK (member_id = current_setting('letsconnect.authz_context', true)
              OR current_setting('letsconnect.service_role', true) = 'dispatcher');
GRANT SELECT, INSERT, UPDATE, DELETE ON letsconnect_opportunities.saved_searches TO letsconnect_app;


-- ---------------------------------------------------------------------------
-- 6. Access-token scope 'contracts:write' (workstream D's contracts API;
--    app/integrations/identity/scopes.py maps /v1/contracts writes to it).
--    Values only appended.
-- ---------------------------------------------------------------------------
ALTER TABLE letsconnect_integration.access_tokens DROP CONSTRAINT IF EXISTS access_tokens_scopes_check;
ALTER TABLE letsconnect_integration.access_tokens ADD CONSTRAINT access_tokens_scopes_check CHECK (
  cardinality(scopes) > 0 AND scopes <@ ARRAY[
    'read','opportunities:write','listings:write','enquiries:write',
    'reviews:write','partnerships:write','notifications:write','contracts:write'
  ]::text[]);

-- =============================================================================
-- 15. letsconnect_integration.ai_events — AI assistance audit and cost [Workstream C, migration 020]
-- One row per AI-assisted call; never the input text. See migrations/020-ai.sql.
-- =============================================================================
CREATE TABLE IF NOT EXISTS letsconnect_integration.ai_events (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  member_id      text NOT NULL,                       -- letsconnect_identity.members(id), no cross-schema FK (convention 3)
  kind           text NOT NULL CHECK (kind IN ('draft', 'read_image', 'shortlist', 'tips', 'proposal')),
  provider       text NOT NULL CHECK (provider IN ('anthropic', 'rules')),
  model          text,                                -- Claude model id, NULL for the rules engine
  input_hash     text NOT NULL CHECK (input_hash ~ '^[0-9a-f]{64}$'),
  latency_ms     integer NOT NULL DEFAULT 0 CHECK (latency_ms >= 0),
  tokens_in      integer NOT NULL DEFAULT 0 CHECK (tokens_in >= 0),
  tokens_out     integer NOT NULL DEFAULT 0 CHECK (tokens_out >= 0),
  outcome        text NOT NULL CHECK (outcome IN (
                   'ok', 'fallback', 'unsupported_without_ai', 'refused',
                   'unreachable', 'rate_limited', 'api_error', 'bad_json', 'error'
                 )),
  credential_id  uuid,                                -- the access token that acted for the member, if any (015)
  created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ai_events_member_day_idx ON letsconnect_integration.ai_events (member_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ai_events_created_idx ON letsconnect_integration.ai_events (created_at DESC);
COMMENT ON TABLE letsconnect_integration.ai_events IS
  '[IMP42] One row per AI-assisted call (draft, read_image, shortlist, tips, proposal): member, provider/model, input hash, latency, tokens, outcome. Never the input text. Immutable; self-only RLS plus analytics operators.';

ALTER TABLE letsconnect_integration.ai_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ai_events_self_or_analytics ON letsconnect_integration.ai_events;
CREATE POLICY ai_events_self_or_analytics ON letsconnect_integration.ai_events
  USING (member_id = current_setting('letsconnect.authz_context', true) OR letsconnect_identity.is_operator('analytics'))
  WITH CHECK (member_id = current_setting('letsconnect.authz_context', true));

-- No UPDATE or DELETE grant: audit rows are immutable.
GRANT SELECT, INSERT ON letsconnect_integration.ai_events TO letsconnect_app;

-- =============================================================================
-- 16. Pre-accept calling [Backend workstream B, migration 023]
-- Same statements as migrations/023-precall.sql (idempotent).
-- =============================================================================

-- 1 -------------------------------------------------------------------------
ALTER TABLE letsconnect_opportunities.opportunities
  ADD COLUMN IF NOT EXISTS allow_precall boolean NOT NULL DEFAULT false;
ALTER TABLE letsconnect_opportunities.opportunities DROP CONSTRAINT IF EXISTS opportunities_allow_precall_type_check;
ALTER TABLE letsconnect_opportunities.opportunities ADD CONSTRAINT opportunities_allow_precall_type_check
  CHECK (NOT allow_precall OR type IN ('employment','local_service'));
COMMENT ON COLUMN letsconnect_opportunities.opportunities.allow_precall IS
  '[IMP-B/L1] Poster lets people call or WhatsApp before accepting an application. Employment and local_service only.';

-- 2 -------------------------------------------------------------------------
ALTER TABLE letsconnect_enquiries.contact_attempts ADD COLUMN IF NOT EXISTS opportunity_id uuid;  -- no cross-schema FK
ALTER TABLE letsconnect_enquiries.contact_attempts ALTER COLUMN enquiry_id DROP NOT NULL;
ALTER TABLE letsconnect_enquiries.contact_attempts DROP CONSTRAINT IF EXISTS contact_attempts_target_check;
ALTER TABLE letsconnect_enquiries.contact_attempts ADD CONSTRAINT contact_attempts_target_check
  CHECK (enquiry_id IS NOT NULL OR opportunity_id IS NOT NULL);
CREATE INDEX IF NOT EXISTS contact_attempts_opportunity_idx
  ON letsconnect_enquiries.contact_attempts (opportunity_id, caller_id, at DESC) WHERE opportunity_id IS NOT NULL;

-- 3 -------------------------------------------------------------------------
ALTER TABLE letsconnect_enquiries.enquiries DROP CONSTRAINT IF EXISTS enquiries_applied_via_check;
ALTER TABLE letsconnect_enquiries.enquiries ADD CONSTRAINT enquiries_applied_via_check
  CHECK (applied_via IN ('form','one_tap','voice','agent','call'));

-- 4 -------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION letsconnect_integration.notify_precall(p_attempt_id uuid, p_texts jsonb)
RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = letsconnect_integration, pg_temp AS $$
DECLARE
  v_caller text := current_setting('letsconnect.authz_context', true);
  a letsconnect_enquiries.contact_attempts%ROWTYPE;
  v_ok boolean;
  v_lang text;
  v_id uuid;
BEGIN
  SELECT * INTO a FROM letsconnect_enquiries.contact_attempts WHERE id = p_attempt_id;
  IF NOT FOUND OR a.caller_id IS DISTINCT FROM v_caller OR a.opportunity_id IS NULL THEN
    RAISE EXCEPTION 'not_your_attempt';
  END IF;
  SELECT true INTO v_ok FROM letsconnect_opportunities.opportunities o
   WHERE o.id = a.opportunity_id AND o.poster_id = a.callee_id AND o.allow_precall;
  IF NOT coalesce(v_ok, false) THEN RAISE EXCEPTION 'precall_off'; END IF;
  IF letsconnect_enquiries.is_blocked(a.callee_id, v_caller) THEN RETURN false; END IF;

  SELECT m.language INTO v_lang FROM letsconnect_identity.members m WHERE m.id = a.callee_id;
  v_lang := coalesce(v_lang, 'en');
  INSERT INTO letsconnect_integration.notifications (member_id, kind, template_id, title, body, link, params, idempotency_key)
  VALUES (a.callee_id, 'precallContact', 'precallContact',
          coalesce(p_texts -> v_lang ->> 'title', p_texts -> 'en' ->> 'title'),
          coalesce(p_texts -> v_lang ->> 'body', p_texts -> 'en' ->> 'body'),
          '/opportunities/' || a.opportunity_id::text,
          jsonb_build_object('opportunity_id', a.opportunity_id, 'attempt_id', a.id, 'channel', a.channel,
                             'enquiry_id', a.enquiry_id),
          'precall:' || a.id::text)
  ON CONFLICT (idempotency_key) DO NOTHING
  RETURNING id INTO v_id;
  RETURN v_id IS NOT NULL;
END;
$$;
REVOKE ALL ON FUNCTION letsconnect_integration.notify_precall(uuid, jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_integration.notify_precall(uuid, jsonb) TO letsconnect_app;

-- =============================================================================
-- 17. Session-granted operator permissions [Admin & Governance Console, migration 024]
-- Same statements as migrations/024-session-admin-permissions.sql (idempotent).
-- Replaces section 1's is_operator() so it also honours letsconnect.authz_permissions.
-- =============================================================================

CREATE OR REPLACE FUNCTION letsconnect_identity.session_permissions()
RETURNS text[]
LANGUAGE sql STABLE
SET search_path = letsconnect_identity, pg_temp
AS $$
  SELECT CASE
           WHEN g IS NULL OR jsonb_typeof(g) <> 'object' OR jsonb_typeof(g -> 'permissions') <> 'array'
             OR (g ->> 'member_id') IS DISTINCT FROM current_setting('letsconnect.authz_context', true)
             OR coalesce(current_setting('letsconnect.authz_context', true), '') = ''
           THEN '{}'::text[]
           ELSE ARRAY(
             SELECT p FROM jsonb_array_elements_text(g -> 'permissions') AS p
              WHERE p = ANY (ARRAY['verification','content','commercial','analytics','moderation'])
           )
         END
    FROM (SELECT nullif(current_setting('letsconnect.authz_permissions', true), '')::jsonb AS g) s;
$$;
COMMENT ON FUNCTION letsconnect_identity.session_permissions() IS
  '[TR-PLAT-01/ADR-012] Operator permissions granted by the platform session (identity resolve admin_scopes), read from the transaction-local letsconnect.authz_permissions setting. Empty unless the setting names the member letsconnect.authz_context currently holds.';

CREATE OR REPLACE FUNCTION letsconnect_identity.is_operator(p_permission text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = letsconnect_identity, pg_temp
AS $$
  SELECT EXISTS (
           SELECT 1 FROM letsconnect_identity.members m
            WHERE m.id = current_setting('letsconnect.authz_context', true)
              AND m.is_operator
              AND (p_permission IS NULL OR p_permission = ANY (m.operator_permissions))
         )
      OR (CASE WHEN p_permission IS NULL
               THEN cardinality(letsconnect_identity.session_permissions()) > 0
               ELSE p_permission = ANY (letsconnect_identity.session_permissions())
          END);
$$;
COMMENT ON FUNCTION letsconnect_identity.is_operator(text) IS
  '[MODULE-ARCHITECTURE-STANDARD §4/§5, extended by migration 024] Shared RLS operator-bypass helper. True when the member row grants the permission (is_operator AND permission in operator_permissions) OR the platform session granted it (session_permissions()). p_permission NULL means "any operator permission".';

GRANT EXECUTE ON FUNCTION letsconnect_identity.session_permissions() TO letsconnect_app;
GRANT EXECUTE ON FUNCTION letsconnect_identity.is_operator(text) TO letsconnect_app;

-- =============================================================================
-- 18. Pre-accept contact channel [Backend workstream B, migration 025]
-- Same statements as migrations/025-precall-channel.sql (idempotent).
-- =============================================================================
ALTER TABLE letsconnect_opportunities.opportunities
  ADD COLUMN IF NOT EXISTS precall_channel text NOT NULL DEFAULT 'whatsapp_only';
ALTER TABLE letsconnect_opportunities.opportunities DROP CONSTRAINT IF EXISTS opportunities_precall_channel_check;
ALTER TABLE letsconnect_opportunities.opportunities ADD CONSTRAINT opportunities_precall_channel_check
  CHECK (precall_channel IN ('call_and_whatsapp','whatsapp_only'));
DO $$
BEGIN
  -- one-time backfill, only while no row has been set to calls yet (keeps re-runs idempotent)
  IF NOT EXISTS (SELECT 1 FROM letsconnect_opportunities.opportunities WHERE precall_channel = 'call_and_whatsapp') THEN
    UPDATE letsconnect_opportunities.opportunities SET precall_channel = 'call_and_whatsapp' WHERE allow_precall;
  END IF;
END $$;
COMMENT ON COLUMN letsconnect_opportunities.opportunities.precall_channel IS
  '[IMP-B/W2] How people may reach the poster before acceptance: whatsapp_only (default) or call_and_whatsapp. The number is visible to whoever uses either.';

-- [IMP-ADMIN] Verification decisions write the listing's verification label
-- (verification_state, claim, state active_verified <-> active_unverified).
-- listings_visibility only lets the owner or a 'content' operator write, so a
-- 'verification'-only operator (the platform's letsconnect.verify scope) was
-- refused by RLS on verify/reject/clearer-copy. This extra permissive UPDATE
-- policy admits exactly that operator for updates; reads and inserts are
-- unchanged. (A member-row operator always held both permissions, which hid
-- the gap.)
DROP POLICY IF EXISTS listings_verification_operator_update ON letsconnect_listings.listings;
CREATE POLICY listings_verification_operator_update ON letsconnect_listings.listings
  FOR UPDATE
  USING (letsconnect_identity.is_operator('verification'))
  WITH CHECK (letsconnect_identity.is_operator('verification'));

-- =============================================================================
-- 19. Trade words and seed marker [Backend workstream B, migration 026]
-- Same statements as migrations/026-trade-words-and-seed-marker.sql (idempotent).
-- =============================================================================

CREATE OR REPLACE FUNCTION pg_temp.add_aliases(p_slug text, p_aliases text[]) RETURNS void LANGUAGE sql AS $$
  UPDATE letsconnect_listings.taxonomy_terms
     SET aliases = ARRAY(SELECT DISTINCT a FROM unnest(aliases || p_aliases) a WHERE a <> '' ORDER BY a),
         updated_at = now()
   WHERE kind = 'capability' AND slug = p_slug;
$$;

SELECT pg_temp.add_aliases('plumbing', ARRAY['plumber','plumbing work','pipe fitting','nal wala','प्लंबर','नलसाज','ప్లంబర్']);
SELECT pg_temp.add_aliases('electrical', ARRAY['electrician','wiring','electrical work','bijli mistri','इलेक्ट्रीशियन','बिजली मिस्त्री','ఎలక్ట్రీషియన్']);
SELECT pg_temp.add_aliases('carpenter', ARRAY['carpentry','woodwork','furniture work','कारपेंटर','बढ़ई','కార్పెంటర్','వడ్రంగి']);
SELECT pg_temp.add_aliases('painter', ARRAY['painting','wall painting','house painting','पेंटर','పెయింటర్']);
SELECT pg_temp.add_aliases('ac_technician', ARRAY['ac repair','ac service','ac mechanic','एसी मैकेनिक','ఏసీ టెక్నీషియన్']);
SELECT pg_temp.add_aliases('tile_fitter', ARRAY['tile fitter','tiles work','टाइल मिस्त्री']);
SELECT pg_temp.add_aliases('mason', ARRAY['masonry','construction worker','राज मिस्त्री','మేస్త్రీ']);
SELECT pg_temp.add_aliases('cook', ARRAY['chef','cooking','kitchen staff','रसोइया','कुक','వంటవాడు','కుక్']);
SELECT pg_temp.add_aliases('driver', ARRAY['driving','cab driver','car driver','ड्राइवर','డ్రైవర్']);
SELECT pg_temp.add_aliases('delivery', ARRAY['delivery executive','delivery rider','डिलीवरी','డెలివరీ']);
SELECT pg_temp.add_aliases('tailoring', ARRAY['tailor','stitching','darzi','दर्जी','टेलर','దర్జీ']);
SELECT pg_temp.add_aliases('beautician', ARRAY['beauty parlour','makeup artist','salon','ब्यूटीशियन','బ్యూటీషియన్']);
SELECT pg_temp.add_aliases('security_guard', ARRAY['security','watchman','guard','सिक्योरिटी गार्ड','సెక్యూరిటీ గార్డ్']);
SELECT pg_temp.add_aliases('maid', ARRAY['house maid','domestic help','kaamwali','घरेलू काम','పనిమనిషి']);
SELECT pg_temp.add_aliases('housekeeping', ARRAY['housekeeper','cleaning staff','हाउसकीपिंग','హౌస్‌కీపింగ్']);
SELECT pg_temp.add_aliases('tutoring', ARRAY['tutor','tuition','home tuition','ट्यूशन','ట్యూషన్']);
SELECT pg_temp.add_aliases('teacher', ARRAY['teaching','टीचर','शिक्षक','టీచర్']);
SELECT pg_temp.add_aliases('accounting', ARRAY['bookkeeping','tally','अकाउंटिंग','అకౌంటింగ్']);
SELECT pg_temp.add_aliases('accountant', ARRAY['accounts assistant','accounts executive','अकाउंटेंट','అకౌంటెంట్']);
SELECT pg_temp.add_aliases('gst_filing', ARRAY['gst','gst return','जीएसटी','జీఎస్టీ']);
SELECT pg_temp.add_aliases('tax', ARRAY['income tax','itr','tax filing','टैक्स','ట్యాక్స్']);
SELECT pg_temp.add_aliases('accountant', ARRAY['ca','chartered accountant','auditor','सीए','సీఏ']);
SELECT pg_temp.add_aliases('accounting', ARRAY['ca','chartered accountant']);
SELECT pg_temp.add_aliases('mechanic', ARRAY['bike mechanic','motor mechanic','मैकेनिक','మెకానిక్']);
SELECT pg_temp.add_aliases('car_repair', ARRAY['car mechanic','garage','car service']);
SELECT pg_temp.add_aliases('telecaller', ARRAY['telecalling','calling executive','टेलीकॉलर','టెలికాలర్']);
SELECT pg_temp.add_aliases('sales', ARRAY['salesman','sales executive','सेल्स','సేల్స్']);
SELECT pg_temp.add_aliases('field_sales', ARRAY['field sales executive','field executive']);
SELECT pg_temp.add_aliases('counter_sales', ARRAY['shop sales','counter staff','showroom sales']);
SELECT pg_temp.add_aliases('data_entry', ARRAY['data entry operator','computer operator','डेटा एंट्री']);
SELECT pg_temp.add_aliases('receptionist', ARRAY['front desk','front office','रिसेप्शनिस्ट']);
SELECT pg_temp.add_aliases('office_assistant', ARRAY['office boy','peon','office helper']);
SELECT pg_temp.add_aliases('software', ARRAY['developer','programmer','software engineer']);
SELECT pg_temp.add_aliases('python', ARRAY['python developer','django']);
SELECT pg_temp.add_aliases('react', ARRAY['react developer','frontend developer','front-end developer']);
SELECT pg_temp.add_aliases('graphic_designer', ARRAY['graphic design','designer','ग्राफिक डिजाइनर']);
SELECT pg_temp.add_aliases('photography', ARRAY['photographer','फोटोग्राफर','ఫోటోగ్రాఫర్']);
SELECT pg_temp.add_aliases('video_editing', ARRAY['video editor','वीडियो एडिटर']);
SELECT pg_temp.add_aliases('bakery', ARRAY['baker','बेकर','బేకర్']);
SELECT pg_temp.add_aliases('cakes', ARRAY['cake maker','home baker']);
SELECT pg_temp.add_aliases('catering', ARRAY['caterer','catering staff','कैटरिंग','క్యాటరింగ్']);
SELECT pg_temp.add_aliases('nurse', ARRAY['nursing','staff nurse','नर्स','నర్స్']);
SELECT pg_temp.add_aliases('labourer', ARRAY['helper','labour','mazdoor','मजदूर','కూలీ']);
SELECT pg_temp.add_aliases('machine_operator', ARRAY['cnc operator','machine operator']);
SELECT pg_temp.add_aliases('digital_marketer', ARRAY['digital marketing','seo']);
SELECT pg_temp.add_aliases('content_writing', ARRAY['content writer','copywriter']);
SELECT pg_temp.add_aliases('social_media', ARRAY['social media manager','instagram marketing']);
SELECT pg_temp.add_aliases('interior_design', ARRAY['interior designer','इंटीरियर डिजाइनर']);
SELECT pg_temp.add_aliases('architecture', ARRAY['architect','आर्किटेक्ट']);
SELECT pg_temp.add_aliases('legal', ARRAY['lawyer','advocate','वकील','న్యాయవాది']);
SELECT pg_temp.add_aliases('yoga', ARRAY['yoga teacher','yoga trainer','योग']);

-- 2 -------------------------------------------------------------------------
ALTER TABLE letsconnect_identity.members ADD COLUMN IF NOT EXISTS seed_batch text;
ALTER TABLE letsconnect_listings.listings ADD COLUMN IF NOT EXISTS seed_batch text;
ALTER TABLE letsconnect_opportunities.opportunities ADD COLUMN IF NOT EXISTS seed_batch text;
COMMENT ON COLUMN letsconnect_opportunities.opportunities.seed_batch IS '[IMP-B] Set only by scripts/seed_marketplace.py (dev data); NULL for real posts.';
CREATE INDEX IF NOT EXISTS opportunities_seed_batch_idx ON letsconnect_opportunities.opportunities (seed_batch) WHERE seed_batch IS NOT NULL;
CREATE INDEX IF NOT EXISTS listings_seed_batch_idx ON letsconnect_listings.listings (seed_batch) WHERE seed_batch IS NOT NULL;

-- =============================================================================
-- 20. Notification texts kept for read-time language [Backend workstream B, migration 027]
-- Same statements as migrations/027-notification-texts.sql (idempotent).
-- =============================================================================

-- notify_interaction_party
CREATE OR REPLACE FUNCTION letsconnect_integration.notify_interaction_party(p_interaction_kind text, p_interaction_id uuid, p_recipient text, p_template text, p_texts jsonb, p_link text, p_idem text)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'letsconnect_integration', 'pg_temp'
AS $function$
DECLARE
  v_caller text := current_setting('letsconnect.authz_context', true);
  v_ok boolean := false;
  v_lang text;
  v_id uuid;
BEGIN
  IF p_interaction_kind = 'enquiry' THEN
    SELECT true INTO v_ok FROM letsconnect_enquiries.enquiries e
     WHERE e.id = p_interaction_id AND v_caller IN (e.sender_id, e.provider_id) AND p_recipient IN (e.sender_id, e.provider_id);
  ELSIF p_interaction_kind = 'partnership' THEN
    SELECT true INTO v_ok FROM letsconnect_enquiries.partnership_requests p
     WHERE p.id = p_interaction_id AND v_caller IN (p.sender_id, p.recipient_id) AND p_recipient IN (p.sender_id, p.recipient_id);
  END IF;
  IF NOT coalesce(v_ok, false) THEN RAISE EXCEPTION 'not_a_party'; END IF;
  IF p_recipient <> v_caller AND letsconnect_enquiries.is_blocked(p_recipient, v_caller) THEN RETURN false; END IF;

  SELECT m.language INTO v_lang FROM letsconnect_identity.members m WHERE m.id = p_recipient;
  v_lang := coalesce(v_lang, 'en');
  INSERT INTO letsconnect_integration.notifications (member_id, kind, template_id, title, body, link, params, idempotency_key)
  VALUES (p_recipient, p_template, p_template,
          coalesce(p_texts -> v_lang ->> 'title', p_texts -> 'en' ->> 'title'),
          coalesce(p_texts -> v_lang ->> 'body', p_texts -> 'en' ->> 'body'),
          p_link, (jsonb_build_object('interaction_kind', p_interaction_kind, 'interaction_id', p_interaction_id) || jsonb_build_object('_texts', p_texts)), p_idem)
  ON CONFLICT (idempotency_key) DO NOTHING
  RETURNING id INTO v_id;
  RETURN v_id IS NOT NULL;
END;
$function$;

-- notify_workspace_member
CREATE OR REPLACE FUNCTION letsconnect_commercial.notify_workspace_member(p_listing_id uuid, p_recipient text, p_template text, p_texts jsonb, p_link text, p_idem text)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'letsconnect_commercial', 'pg_temp'
AS $function$
DECLARE
  v_role text;
  v_lang text;
  v_id uuid;
BEGIN
  SELECT w.role INTO v_role FROM letsconnect_commercial.workspace_context(p_listing_id) w;
  IF coalesce(v_role, 'none') NOT IN ('owner', 'admin') THEN RAISE EXCEPTION 'role_not_allowed'; END IF;
  IF NOT EXISTS (SELECT 1 FROM letsconnect_commercial.workspace_members wm
                  WHERE wm.listing_id = p_listing_id::text AND wm.member_id = p_recipient) THEN
    RAISE EXCEPTION 'not_a_workspace_member';
  END IF;
  SELECT m.language INTO v_lang FROM letsconnect_identity.members m WHERE m.id = p_recipient;
  v_lang := coalesce(v_lang, 'en');
  INSERT INTO letsconnect_integration.notifications (member_id, kind, template_id, title, body, link, params, idempotency_key)
  VALUES (p_recipient, p_template, p_template,
          coalesce(p_texts -> v_lang ->> 'title', p_texts -> 'en' ->> 'title'),
          coalesce(p_texts -> v_lang ->> 'body', p_texts -> 'en' ->> 'body'),
          p_link, (jsonb_build_object('listing_id', p_listing_id) || jsonb_build_object('_texts', p_texts)), p_idem)
  ON CONFLICT (idempotency_key) DO NOTHING
  RETURNING id INTO v_id;
  RETURN v_id IS NOT NULL;
END;
$function$;

-- apply_seeker_charge_reports
CREATE OR REPLACE FUNCTION letsconnect_trust_safety.apply_seeker_charge_reports(p_opportunity_id uuid, p_threshold integer, p_texts jsonb)
 RETURNS TABLE(reporters integer, paused boolean, case_id uuid)
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'letsconnect_trust_safety', 'pg_temp'
AS $function$
DECLARE
  v_case uuid;
  v_poster text;
  v_state text;
  v_title text;
  v_n int := 0;
  v_paused boolean := false;
  v_lang text;
BEGIN
  SELECT c.id INTO v_case FROM letsconnect_trust_safety.moderation_cases c
   WHERE c.object_kind = 'opportunity' AND c.object_id = p_opportunity_id AND c.state IN ('open','in_review','escalated')
   ORDER BY c.created_at LIMIT 1;
  IF v_case IS NULL THEN RETURN QUERY SELECT 0, false, NULL::uuid; RETURN; END IF;

  SELECT count(DISTINCT r.reporter_id)::int INTO v_n FROM letsconnect_trust_safety.reports r
   WHERE r.case_id = v_case AND r.reason = 'asked_for_money';

  IF v_n >= p_threshold THEN
    SELECT o.poster_id, o.state, o.title INTO v_poster, v_state, v_title
      FROM letsconnect_opportunities.opportunities o WHERE o.id = p_opportunity_id FOR UPDATE;
    IF v_state IN ('active','stale') THEN
      UPDATE letsconnect_opportunities.opportunities
         SET state = 'paused', state_reason = 'seeker_charge_reports', distribution_limited = true, updated_at = now()
       WHERE id = p_opportunity_id;
      v_paused := true;
      SELECT m.language INTO v_lang FROM letsconnect_identity.members m WHERE m.id = v_poster;
      v_lang := coalesce(v_lang, 'en');
      INSERT INTO letsconnect_integration.notifications (member_id, kind, template_id, title, body, link, params, idempotency_key)
      VALUES (v_poster, 'opportunityPausedSeekerCharge', 'opportunityPausedSeekerCharge',
              coalesce(p_texts -> v_lang ->> 'title', p_texts -> 'en' ->> 'title'),
              coalesce(p_texts -> v_lang ->> 'body', p_texts -> 'en' ->> 'body'),
              '/opportunities/' || p_opportunity_id::text,
              (jsonb_build_object('opportunity_id', p_opportunity_id, 'case_id', v_case) || jsonb_build_object('_texts', p_texts)),
              'seeker_charge_paused:' || p_opportunity_id::text)
      ON CONFLICT (idempotency_key) DO NOTHING;
    END IF;
    UPDATE letsconnect_trust_safety.moderation_cases c
       SET severity = CASE WHEN c.severity = 'critical' THEN c.severity ELSE 'high' END,
           distribution_limited = true,
           primary_reason = 'asked_for_money',
           target_due_at = LEAST(c.target_due_at, now() + letsconnect_trust_safety.target_interval('high')),
           updated_at = now()
     WHERE c.id = v_case;
  END IF;
  RETURN QUERY SELECT v_n, v_paused, v_case;
END;
$function$;

-- notify_party
CREATE OR REPLACE FUNCTION letsconnect_contracts.notify_party(p_contract_id uuid, p_recipient text, p_template text, p_texts jsonb, p_link text, p_idem text)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'letsconnect_contracts', 'pg_temp'
AS $function$
DECLARE
  v_caller text := current_setting('letsconnect.authz_context', true);
  c letsconnect_contracts.contracts%ROWTYPE;
  v_lang text;
  v_id uuid;
BEGIN
  SELECT * INTO c FROM letsconnect_contracts.contracts WHERE id = p_contract_id;
  IF c.id IS NULL OR p_recipient NOT IN (c.client_member_id, c.provider_member_id) THEN RAISE EXCEPTION 'not_a_party'; END IF;
  IF v_caller NOT IN (c.client_member_id, c.provider_member_id) AND NOT letsconnect_identity.is_operator('moderation') THEN
    RAISE EXCEPTION 'not_a_party';
  END IF;
  IF p_recipient <> v_caller AND letsconnect_enquiries.is_blocked(p_recipient, v_caller) THEN RETURN false; END IF;

  SELECT m.language INTO v_lang FROM letsconnect_identity.members m WHERE m.id = p_recipient;
  v_lang := coalesce(v_lang, 'en');
  INSERT INTO letsconnect_integration.notifications (member_id, kind, template_id, title, body, link, params, idempotency_key)
  VALUES (p_recipient, p_template, p_template,
          coalesce(p_texts -> v_lang ->> 'title', p_texts -> 'en' ->> 'title'),
          coalesce(p_texts -> v_lang ->> 'body', p_texts -> 'en' ->> 'body'),
          p_link, (jsonb_build_object('contract_id', p_contract_id) || jsonb_build_object('_texts', p_texts)), p_idem)
  ON CONFLICT (idempotency_key) DO NOTHING
  RETURNING id INTO v_id;
  RETURN v_id IS NOT NULL;
END;
$function$;

-- notify_precall
CREATE OR REPLACE FUNCTION letsconnect_integration.notify_precall(p_attempt_id uuid, p_texts jsonb)
 RETURNS boolean
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'letsconnect_integration', 'pg_temp'
AS $function$
DECLARE
  v_caller text := current_setting('letsconnect.authz_context', true);
  a letsconnect_enquiries.contact_attempts%ROWTYPE;
  v_ok boolean;
  v_lang text;
  v_id uuid;
BEGIN
  SELECT * INTO a FROM letsconnect_enquiries.contact_attempts WHERE id = p_attempt_id;
  IF NOT FOUND OR a.caller_id IS DISTINCT FROM v_caller OR a.opportunity_id IS NULL THEN
    RAISE EXCEPTION 'not_your_attempt';
  END IF;
  SELECT true INTO v_ok FROM letsconnect_opportunities.opportunities o
   WHERE o.id = a.opportunity_id AND o.poster_id = a.callee_id AND o.allow_precall;
  IF NOT coalesce(v_ok, false) THEN RAISE EXCEPTION 'precall_off'; END IF;
  IF letsconnect_enquiries.is_blocked(a.callee_id, v_caller) THEN RETURN false; END IF;

  SELECT m.language INTO v_lang FROM letsconnect_identity.members m WHERE m.id = a.callee_id;
  v_lang := coalesce(v_lang, 'en');
  INSERT INTO letsconnect_integration.notifications (member_id, kind, template_id, title, body, link, params, idempotency_key)
  VALUES (a.callee_id, 'precallContact', 'precallContact',
          coalesce(p_texts -> v_lang ->> 'title', p_texts -> 'en' ->> 'title'),
          coalesce(p_texts -> v_lang ->> 'body', p_texts -> 'en' ->> 'body'),
          '/opportunities/' || a.opportunity_id::text,
          (jsonb_build_object('opportunity_id', a.opportunity_id, 'attempt_id', a.id, 'channel', a.channel,
                             'enquiry_id', a.enquiry_id) || jsonb_build_object('_texts', p_texts)),
          'precall:' || a.id::text)
  ON CONFLICT (idempotency_key) DO NOTHING
  RETURNING id INTO v_id;
  RETURN v_id IS NOT NULL;
END;
$function$;

-- =============================================================================
-- [026] One LetsConnect profile per member (see migrations/026-one-profile-per-member.sql
-- for the consolidation, the search trigger, ensure_member() and nearest_locality()).
-- The profile is the member's one live listings row; a business is a section of it.
-- =============================================================================
ALTER TABLE letsconnect_listings.listings
  ADD COLUMN IF NOT EXISTS business_name        text,
  ADD COLUMN IF NOT EXISTS business_headline    text,
  ADD COLUMN IF NOT EXISTS business_description text,
  ADD COLUMN IF NOT EXISTS merged_from          jsonb NOT NULL DEFAULT '[]';
CREATE UNIQUE INDEX IF NOT EXISTS listings_one_profile_per_owner
  ON letsconnect_listings.listings (owner_id)
  WHERE state IN ('draft','submitted','active_unverified','active_verified');

-- =============================================================================
-- [028] Trust pack (see migrations/028-trust-pack.sql for the functions:
-- listing_promotion_forbidden, paid_on_time_due/_counts, record_operator_action,
-- file_appeal v2, object_is_held, my_restriction_cases, badge_inputs fix,
-- cancel_profession_restricted_promotions, the RLS policies and the seed rules).
-- =============================================================================
CREATE TABLE IF NOT EXISTS letsconnect_listings.profession_rules (
  id                       serial PRIMARY KEY,
  term_kind                text NOT NULL CHECK (term_kind IN ('category','capability')),
  term_slug                text NOT NULL,
  profession               text NOT NULL,
  regulator                text NOT NULL,
  rule_reference           text NOT NULL,
  allow_promotion          boolean NOT NULL DEFAULT true,
  allow_public_reviews     boolean NOT NULL DEFAULT true,
  allow_ranking_boost      boolean NOT NULL DEFAULT true,
  allow_public_prices      boolean NOT NULL DEFAULT true,
  permitted_profile_fields text[],
  note_key                 text,
  rules_checked_on         date NOT NULL,
  source_url               text,
  active                   boolean NOT NULL DEFAULT true,
  created_at               timestamptz NOT NULL DEFAULT now(),
  updated_at               timestamptz NOT NULL DEFAULT now(),
  UNIQUE (term_kind, term_slug)
);
CREATE TABLE IF NOT EXISTS letsconnect_reviews.paid_on_time_asks (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  source_kind    text NOT NULL CHECK (source_kind IN ('milestone','hire')),
  source_id      uuid NOT NULL,
  payer_id       text NOT NULL,
  payee_id       text NOT NULL,
  title          text,
  opportunity_id uuid,
  contract_id    uuid,
  asked_at       timestamptz NOT NULL DEFAULT now(),
  answer         boolean,
  answered_at    timestamptz,
  CHECK (payer_id <> payee_id),
  CHECK ((answer IS NULL) = (answered_at IS NULL)),
  UNIQUE (source_kind, source_id)
);
CREATE TABLE IF NOT EXISTS letsconnect_listings.council_credentials (
  id                     uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  listing_id             uuid NOT NULL REFERENCES letsconnect_listings.listings(id) ON DELETE CASCADE,
  member_id              text NOT NULL,
  credential_type        text NOT NULL CHECK (credential_type IN (
                           'icai_membership','medical_council_registration','allied_health_registration',
                           'bar_council_enrolment','coa_registration','digilocker_document')),
  council                text NOT NULL,
  registration_number    text NOT NULL,
  registered_on          date,
  document_uri           text,
  status                 text NOT NULL DEFAULT 'claimed' CHECK (status IN ('claimed','verified','expired','failed')),
  check_source           text CHECK (check_source IN ('dev_stub','registry','operator')),
  last_attempt_at        timestamptz,
  last_checked_at        timestamptz,
  verified_at            timestamptz,
  expires_at             timestamptz,
  checked_by             text,
  check_note             text CHECK (check_note IS NULL OR char_length(check_note) <= 300),
  verification_record_id uuid REFERENCES letsconnect_listings.verification_records(id) ON DELETE SET NULL,
  created_at             timestamptz NOT NULL DEFAULT now(),
  updated_at             timestamptz NOT NULL DEFAULT now(),
  CHECK (char_length(registration_number) BETWEEN 3 AND 60),
  UNIQUE (listing_id, credential_type)
);
ALTER TABLE letsconnect_trust_safety.moderation_cases DROP CONSTRAINT IF EXISTS moderation_cases_source_check;
ALTER TABLE letsconnect_trust_safety.moderation_cases ADD CONSTRAINT moderation_cases_source_check
  CHECK (source = ANY (ARRAY['report'::text, 'auto_flag'::text, 'review_dispute'::text, 'operator'::text]));

-- ============================================================================
-- 029 Voice interview (2026-09-30): what a person brings to work, and the
-- 'interview' AI audit kind. See migrations/029-voice-interview.sql.
-- ============================================================================
ALTER TABLE letsconnect_listings.listings
  ADD COLUMN IF NOT EXISTS own_assets text[] NOT NULL DEFAULT '{}';
ALTER TABLE letsconnect_listings.listings DROP CONSTRAINT IF EXISTS listings_own_assets_check;
ALTER TABLE letsconnect_listings.listings ADD CONSTRAINT listings_own_assets_check
  CHECK (own_assets <@ ARRAY['two_wheeler', 'four_wheeler', 'driving_licence', 'smartphone', 'laptop', 'own_tools']::text[]);
ALTER TABLE letsconnect_integration.ai_events DROP CONSTRAINT IF EXISTS ai_events_kind_check;
ALTER TABLE letsconnect_integration.ai_events ADD CONSTRAINT ai_events_kind_check
  CHECK (kind IN ('draft', 'read_image', 'shortlist', 'tips', 'proposal', 'interview'));

-- ============================================================================
-- 030 Member taste (2026-09-30): recommendations that learn from the member's
-- own actions over content attributes only. letsconnect_privacy.member_taste (RLS:
-- the member and the dispatcher, never operators), member_opportunity.
-- more_like_this_at, privacy_settings.personalised_recommendations, and three
-- self-or-dispatcher SECURITY DEFINER reads (personalisation_allowed,
-- member_taste_events, member_taste_listing_events) that return no person
-- columns. See migrations/030-member-taste.sql for the reasoning.
-- ============================================================================
CREATE TABLE IF NOT EXISTS letsconnect_privacy.member_taste (
  member_id    text PRIMARY KEY,
  model        jsonb NOT NULL DEFAULT '{}',
  fingerprint  text,
  reset_at     timestamptz,
  removed      jsonb NOT NULL DEFAULT '{}',   -- {item_id: iso timestamp}: actions before it no longer count for that item
  updated_at   timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE letsconnect_privacy.member_taste IS
  'Learned recommendation taste per member, from their own actions over content attributes only. Member and dispatcher only; never operators.';

ALTER TABLE letsconnect_privacy.member_taste ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS member_taste_self_or_dispatcher ON letsconnect_privacy.member_taste;
CREATE POLICY member_taste_self_or_dispatcher ON letsconnect_privacy.member_taste
  USING (member_id = current_setting('letsconnect.authz_context', true)
         OR current_setting('letsconnect.service_role', true) = 'dispatcher')
  WITH CHECK (member_id = current_setting('letsconnect.authz_context', true)
              OR current_setting('letsconnect.service_role', true) = 'dispatcher');
GRANT SELECT, INSERT, UPDATE, DELETE ON letsconnect_privacy.member_taste TO letsconnect_app;

ALTER TABLE letsconnect_opportunities.member_opportunity
  ADD COLUMN IF NOT EXISTS more_like_this_at timestamptz;

ALTER TABLE letsconnect_privacy.privacy_settings
  ADD COLUMN IF NOT EXISTS personalised_recommendations boolean NOT NULL DEFAULT true;

CREATE OR REPLACE FUNCTION letsconnect_privacy.personalisation_allowed(p_member_id text)
RETURNS boolean
LANGUAGE plpgsql STABLE SECURITY DEFINER
SET search_path = letsconnect_privacy, pg_temp
AS $$
DECLARE
  v boolean;
BEGIN
  IF p_member_id IS DISTINCT FROM current_setting('letsconnect.authz_context', true)
     AND current_setting('letsconnect.service_role', true) IS DISTINCT FROM 'dispatcher' THEN
    RAISE EXCEPTION 'personalisation_allowed() is for the member themself or the dispatcher';
  END IF;
  SELECT ps.personalised_recommendations AND ps.behavioral_analytics INTO v
    FROM letsconnect_privacy.privacy_settings ps WHERE ps.member_id = p_member_id;
  RETURN coalesce(v, true);
END;
$$;
GRANT EXECUTE ON FUNCTION letsconnect_privacy.personalisation_allowed(text) TO letsconnect_app;

CREATE OR REPLACE FUNCTION letsconnect_opportunities.member_taste_events(p_member_id text, p_since timestamptz)
RETURNS TABLE(
  opportunity_id uuid, title text, type text, work_mode text, shift text, required_capabilities text[],
  experience_min_months smallint, salary_min_paise bigint, salary_max_paise bigint,
  budget_min_paise bigint, budget_max_paise bigint, budget_paise bigint, lat double precision, lng double precision,
  saved_at timestamptz, viewed_at timestamptz, hidden_at timestamptz, hidden_reason text, shared_at timestamptz,
  external_opened_at timestamptz, completed_at timestamptz, more_like_this_at timestamptz,
  applied_at timestamptz, hired_at timestamptz, withdrawn_at timestamptz
)
LANGUAGE plpgsql STABLE SECURITY DEFINER
SET search_path = letsconnect_opportunities, pg_temp
AS $$
BEGIN
  IF p_member_id IS DISTINCT FROM current_setting('letsconnect.authz_context', true)
     AND current_setting('letsconnect.service_role', true) IS DISTINCT FROM 'dispatcher' THEN
    RAISE EXCEPTION 'member_taste_events() is for the member themself or the dispatcher';
  END IF;
  RETURN QUERY
    WITH acts AS (
      SELECT mo.opportunity_id AS oid, mo.saved_at, mo.viewed_at, mo.hidden_at, mo.hidden_reason, mo.shared_at,
             mo.external_opened_at, mo.completed_at, mo.more_like_this_at,
             NULL::timestamptz AS applied_at, NULL::timestamptz AS hired_at, NULL::timestamptz AS withdrawn_at
        FROM letsconnect_opportunities.member_opportunity mo
       WHERE mo.member_id = p_member_id
      UNION ALL
      SELECT e.opportunity_id, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL,
             e.created_at,
             CASE WHEN e.stage = 'hired' THEN coalesce(e.stage_changed_at, e.updated_at) END,
             CASE WHEN e.state = 'withdrawn' THEN e.updated_at END
        FROM letsconnect_enquiries.enquiries e
       WHERE e.sender_id = p_member_id AND e.opportunity_id IS NOT NULL
    ), merged AS (
      SELECT oid, max(a.saved_at) AS saved_at, max(a.viewed_at) AS viewed_at, max(a.hidden_at) AS hidden_at,
             max(a.hidden_reason) AS hidden_reason, max(a.shared_at) AS shared_at,
             max(a.external_opened_at) AS external_opened_at, max(a.completed_at) AS completed_at,
             max(a.more_like_this_at) AS more_like_this_at, max(a.applied_at) AS applied_at,
             max(a.hired_at) AS hired_at, max(a.withdrawn_at) AS withdrawn_at
        FROM acts a GROUP BY oid
    )
    SELECT o.id, o.title, o.type, o.work_mode, o.shift, o.required_capabilities,
           o.experience_min_months, o.salary_min_paise, o.salary_max_paise,
           o.budget_min_paise, o.budget_max_paise, o.budget_paise, o.lat, o.lng,
           m.saved_at, m.viewed_at, m.hidden_at, m.hidden_reason, m.shared_at,
           m.external_opened_at, m.completed_at, m.more_like_this_at, m.applied_at, m.hired_at, m.withdrawn_at
      FROM merged m
      JOIN letsconnect_opportunities.opportunities o ON o.id = m.oid
     WHERE o.poster_id <> p_member_id          -- your own posts teach nothing about what you look for
       AND o.state <> 'removed'                -- a post taken down by moderation teaches nothing
       AND greatest(m.saved_at, m.viewed_at, m.hidden_at, m.shared_at, m.external_opened_at, m.completed_at,
                    m.more_like_this_at, m.applied_at, m.hired_at, m.withdrawn_at) >= p_since
     ORDER BY o.id
     LIMIT 600;
END;
$$;
GRANT EXECUTE ON FUNCTION letsconnect_opportunities.member_taste_events(text, timestamptz) TO letsconnect_app;

CREATE OR REPLACE FUNCTION letsconnect_listings.member_taste_listing_events(p_member_id text, p_since timestamptz)
RETURNS TABLE(
  listing_id uuid, kind text, capabilities text[], categories text[], lat double precision, lng double precision,
  saved_at timestamptz, viewed_at timestamptz, contacted_at timestamptz
)
LANGUAGE plpgsql STABLE SECURITY DEFINER
SET search_path = letsconnect_listings, pg_temp
AS $$
BEGIN
  IF p_member_id IS DISTINCT FROM current_setting('letsconnect.authz_context', true)
     AND current_setting('letsconnect.service_role', true) IS DISTINCT FROM 'dispatcher' THEN
    RAISE EXCEPTION 'member_taste_listing_events() is for the member themself or the dispatcher';
  END IF;
  RETURN QUERY
    WITH acts AS (
      SELECT ml.listing_id AS lid, ml.saved_at, ml.viewed_at, NULL::timestamptz AS contacted_at
        FROM letsconnect_listings.member_listing ml WHERE ml.member_id = p_member_id
      UNION ALL
      SELECT e.listing_id, NULL, NULL, e.created_at
        FROM letsconnect_enquiries.enquiries e
       WHERE e.sender_id = p_member_id AND e.listing_id IS NOT NULL AND e.opportunity_id IS NULL
    ), merged AS (
      SELECT lid, max(a.saved_at) AS saved_at, max(a.viewed_at) AS viewed_at, max(a.contacted_at) AS contacted_at
        FROM acts a GROUP BY lid
    )
    SELECT l.id, l.kind, CASE WHEN l.capability_visible THEN l.capabilities ELSE '{}'::text[] END,
           l.categories, l.lat, l.lng, m.saved_at, m.viewed_at, m.contacted_at
      FROM merged m
      JOIN letsconnect_listings.listings l ON l.id = m.lid
     WHERE l.owner_id <> p_member_id
       AND greatest(m.saved_at, m.viewed_at, m.contacted_at) >= p_since
     ORDER BY l.id
     LIMIT 300;
END;
$$;
GRANT EXECUTE ON FUNCTION letsconnect_listings.member_taste_listing_events(text, timestamptz) TO letsconnect_app;
