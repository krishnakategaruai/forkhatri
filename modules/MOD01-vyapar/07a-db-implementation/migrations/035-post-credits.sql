-- [FR78, owner 2026-12-09] Post credits: one credit is one post. Two free a
-- month for everyone; after that, recharge or wait for next month's. A plan
-- adds its own monthly credits. Editing, pausing and resuming cost nothing.
--
-- Also repairs a live fault: migration 017 replaced apply_payment_result() with
-- a boost-only body, so a paid plan or campaign never became active. Section 4
-- is migration 007's full version, with 017's custom boost length kept.
-- Traces to: BR26, FR33, FR35, FR51, FR78

-- 1. Catalogue ----------------------------------------------------------------
ALTER TABLE vyapar_commercial.products ADD COLUMN IF NOT EXISTS credits int CHECK (credits IS NULL OR credits BETWEEN 1 AND 1000);
COMMENT ON COLUMN vyapar_commercial.products.credits IS
  '[FR78] post_credits: posts in the pack. workspace: posts included each month. NULL otherwise.';
ALTER TABLE vyapar_commercial.products DROP CONSTRAINT IF EXISTS products_kind_check;
ALTER TABLE vyapar_commercial.products ADD CONSTRAINT products_kind_check CHECK (kind IN ('boost','workspace','campaign','post_credits'));
UPDATE vyapar_commercial.products SET credits = 10 WHERE kind = 'workspace' AND credits IS NULL;
-- Starting prices to test, not findings (REVENUE-PLAN.md). A change is a new version in the admin console.
INSERT INTO vyapar_commercial.products (id, version, kind, name, description, duration_days, billing, price_paise, credits) VALUES
  ('post_credits_1', 1, 'post_credits', 'Post credits · 1', 'One more post', NULL, 'one_time', 9900, 1),
  ('post_credits_5', 1, 'post_credits', 'Post credits · 5', 'Five more posts', NULL, 'one_time', 44900, 5),
  ('post_credits_10', 1, 'post_credits', 'Post credits · 10', 'Ten more posts', NULL, 'one_time', 79900, 10)
ON CONFLICT (id, version) DO NOTHING;
ALTER TABLE vyapar_payments.payment_orders DROP CONSTRAINT IF EXISTS payment_orders_kind_check;
ALTER TABLE vyapar_payments.payment_orders ADD CONSTRAINT payment_orders_kind_check
  CHECK (kind IN ('promotion','entitlement','campaign','contract_milestone','post_credits'));

-- 2. Packs bought and credits used ----------------------------------------------
CREATE TABLE IF NOT EXISTS vyapar_commercial.post_credit_orders (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id         text NOT NULL,
  product_id       text NOT NULL,
  product_version  int NOT NULL,
  credits          int NOT NULL CHECK (credits > 0),
  price_paise      bigint NOT NULL,
  tax_paise        bigint NOT NULL,
  state            text NOT NULL DEFAULT 'awaiting_payment' CHECK (state IN ('awaiting_payment','active','refunded')),
  payment_order_id uuid,
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (product_id, product_version) REFERENCES vyapar_commercial.products(id, version)
);
CREATE INDEX IF NOT EXISTS post_credit_orders_owner_idx ON vyapar_commercial.post_credit_orders (owner_id, state);

-- One row per credit used. Never updated: the balance is always counted from here.
CREATE TABLE IF NOT EXISTS vyapar_commercial.post_credit_uses (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  opportunity_id uuid NOT NULL,  -- no cross-schema FK; kept when the post goes
  member_id      text NOT NULL,
  source         text NOT NULL CHECK (source IN ('free','plan','bought')),
  entitlement_id uuid,
  order_id       uuid REFERENCES vyapar_commercial.post_credit_orders(id) ON DELETE CASCADE,
  used_at        timestamptz NOT NULL DEFAULT now(),
  CHECK ((source = 'plan') = (entitlement_id IS NOT NULL) AND (source = 'bought') = (order_id IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS post_credit_uses_member_idx ON vyapar_commercial.post_credit_uses (member_id, used_at);
CREATE INDEX IF NOT EXISTS post_credit_uses_entitlement_idx ON vyapar_commercial.post_credit_uses (entitlement_id, used_at) WHERE entitlement_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS post_credit_uses_order_idx ON vyapar_commercial.post_credit_uses (order_id) WHERE order_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS post_credit_uses_opportunity_idx ON vyapar_commercial.post_credit_uses (opportunity_id);

ALTER TABLE vyapar_commercial.post_credit_orders ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS post_credit_orders_owner ON vyapar_commercial.post_credit_orders;
CREATE POLICY post_credit_orders_owner ON vyapar_commercial.post_credit_orders
  USING (owner_id = current_setting('vyapar.authz_context', true) OR vyapar_identity.is_operator('commercial'))
  WITH CHECK (owner_id = current_setting('vyapar.authz_context', true) AND state = 'awaiting_payment');
ALTER TABLE vyapar_commercial.post_credit_uses ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS post_credit_uses_member ON vyapar_commercial.post_credit_uses;
CREATE POLICY post_credit_uses_member ON vyapar_commercial.post_credit_uses
  USING (member_id = current_setting('vyapar.authz_context', true) OR vyapar_identity.is_operator('commercial'));
-- The app may start an order; only the functions below activate one or use a credit.
REVOKE ALL ON vyapar_commercial.post_credit_orders, vyapar_commercial.post_credit_uses FROM vyapar_app;
GRANT SELECT, INSERT ON vyapar_commercial.post_credit_orders TO vyapar_app;
GRANT SELECT ON vyapar_commercial.post_credit_uses TO vyapar_app;

-- Account deletion (033) ends by deleting the member row; these go with it. The payment order stays, as 033 documents.
CREATE OR REPLACE FUNCTION vyapar_commercial.erase_post_credits() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = vyapar_commercial, pg_temp AS $$
BEGIN
  DELETE FROM vyapar_commercial.post_credit_uses WHERE member_id = OLD.id;
  DELETE FROM vyapar_commercial.post_credit_orders WHERE owner_id = OLD.id;
  RETURN OLD;
END;
$$;
DROP TRIGGER IF EXISTS members_erase_post_credits ON vyapar_identity.members;
CREATE TRIGGER members_erase_post_credits BEFORE DELETE ON vyapar_identity.members
  FOR EACH ROW EXECUTE FUNCTION vyapar_commercial.erase_post_credits();

-- 3. Balance and use --------------------------------------------------------------
-- Every source the caller can use now, in the order it is used: what runs out first goes first.
CREATE OR REPLACE FUNCTION vyapar_commercial.post_credit_sources(p_free int, p_offset_minutes int)
RETURNS TABLE(source text, ref_id uuid, granted int, used int, resets_at timestamptz)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = vyapar_commercial, pg_temp AS $$  -- VOLATILE: must see rows committed while use_post_credit waited for its locks
#variable_conflict use_column
DECLARE
  v_me text := current_setting('vyapar.authz_context', true);
  v_shift interval := make_interval(mins => p_offset_minutes);
  v_month timestamp := date_trunc('month', (now() AT TIME ZONE 'UTC') + v_shift);
BEGIN
  IF coalesce(v_me, '') = '' THEN RETURN; END IF;
  RETURN QUERY SELECT 'free'::text, NULL::uuid, p_free,
    (SELECT count(*)::int FROM vyapar_commercial.post_credit_uses u
      WHERE u.member_id = v_me AND u.source = 'free' AND u.used_at >= (v_month - v_shift) AT TIME ZONE 'UTC'),
    (v_month + interval '1 month' - v_shift) AT TIME ZONE 'UTC';
  -- A plan's month runs from the day it started, also for a yearly plan. The team shares it.
  RETURN QUERY
    SELECT 'plan'::text, e.id, p.credits,
           (SELECT count(*)::int FROM vyapar_commercial.post_credit_uses u
             WHERE u.entitlement_id = e.id AND u.used_at >= e.starts_at + make_interval(months => k.n)),
           e.starts_at + make_interval(months => k.n + 1)
      FROM vyapar_commercial.entitlements e
      JOIN vyapar_commercial.products p ON p.id = e.product_id AND p.version = e.product_version AND p.credits IS NOT NULL
      CROSS JOIN LATERAL (SELECT (extract(year FROM age(now(), e.starts_at)) * 12 + extract(month FROM age(now(), e.starts_at)))::int AS n) k
     WHERE e.state = 'active' AND e.starts_at IS NOT NULL
       AND (e.owner_id = v_me OR vyapar_commercial.is_workspace_collaborator(e.listing_id))
     ORDER BY e.starts_at;
  RETURN QUERY
    SELECT 'bought'::text, o.id, o.credits,
           (SELECT count(*)::int FROM vyapar_commercial.post_credit_uses u WHERE u.order_id = o.id), NULL::timestamptz
      FROM vyapar_commercial.post_credit_orders o WHERE o.owner_id = v_me AND o.state = 'active' ORDER BY o.created_at;
END;
$$;
REVOKE ALL ON FUNCTION vyapar_commercial.post_credit_sources(int, int) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION vyapar_commercial.post_credit_sources(int, int) TO vyapar_app;

-- Uses one credit for the caller's own post. Returns the source, 'already' when this
-- post has paid (p_again = false), or NULL when nothing is left. Locks are taken
-- before counting, so two posts at once cannot share the last credit.
CREATE OR REPLACE FUNCTION vyapar_commercial.use_post_credit(p_opportunity_id uuid, p_again boolean, p_free int, p_offset_minutes int)
RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = vyapar_commercial, pg_temp AS $$
#variable_conflict use_column
DECLARE
  v_me text := current_setting('vyapar.authz_context', true);
  s record;
BEGIN
  PERFORM 1 FROM vyapar_opportunities.opportunities o WHERE o.id = p_opportunity_id AND o.poster_id = v_me;
  IF NOT FOUND THEN RAISE EXCEPTION 'not_your_post'; END IF;
  PERFORM pg_advisory_xact_lock(hashtextextended('post_credits:' || v_me, 0));
  IF NOT p_again AND EXISTS (SELECT 1 FROM vyapar_commercial.post_credit_uses u WHERE u.opportunity_id = p_opportunity_id) THEN
    RETURN 'already';
  END IF;
  PERFORM 1 FROM vyapar_commercial.entitlements e
    WHERE e.state = 'active' AND (e.owner_id = v_me OR vyapar_commercial.is_workspace_collaborator(e.listing_id)) ORDER BY e.id FOR UPDATE;
  FOR s IN SELECT * FROM vyapar_commercial.post_credit_sources(p_free, p_offset_minutes) LOOP
    IF s.used < s.granted THEN
      INSERT INTO vyapar_commercial.post_credit_uses (opportunity_id, member_id, source, entitlement_id, order_id)
      VALUES (p_opportunity_id, v_me, s.source, CASE WHEN s.source = 'plan' THEN s.ref_id END, CASE WHEN s.source = 'bought' THEN s.ref_id END);
      RETURN s.source;
    END IF;
  END LOOP;
  RETURN NULL;
END;
$$;
REVOKE ALL ON FUNCTION vyapar_commercial.use_post_credit(uuid, boolean, int, int) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION vyapar_commercial.use_post_credit(uuid, boolean, int, int) TO vyapar_app;

-- 4. Payment results: boosts, plans, campaigns and post credits --------------------
CREATE OR REPLACE FUNCTION vyapar_commercial.apply_payment_result(
  p_kind text, p_ref_id uuid, p_payment_order_id uuid, p_outcome text
) RETURNS TABLE(owner_id text, from_state text, to_state text, ends_at timestamptz)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = vyapar_commercial, pg_temp AS $$
#variable_conflict use_column
DECLARE
  r vyapar_commercial.promotions%ROWTYPE;
  en vyapar_commercial.entitlements%ROWTYPE;
  c vyapar_commercial.campaigns%ROWTYPE;
  pc vyapar_commercial.post_credit_orders%ROWTYPE;
  v_days int;
  v_to text;
  v_ends timestamptz;
BEGIN
  IF coalesce(current_setting('vyapar.service_role', true), '') NOT IN ('payment_webhook', 'dispatcher') THEN
    RAISE EXCEPTION 'service_role_required';
  END IF;

  IF p_kind = 'promotion' THEN
    SELECT * INTO r FROM vyapar_commercial.promotions WHERE id = p_ref_id FOR UPDATE;
    IF NOT FOUND THEN RETURN; END IF;
    v_ends := r.ends_at;
    IF p_outcome = 'succeeded' AND r.state = 'awaiting_payment' THEN
      SELECT duration_days INTO v_days FROM vyapar_commercial.products WHERE id = r.product_id AND version = r.product_version;
      v_ends := now() + make_interval(days => coalesce(r.duration_days, v_days, 7));  -- a custom-length boost carries its own days (017)
      UPDATE vyapar_commercial.promotions
         SET state = 'active', starts_at = now(), ends_at = v_ends, payment_order_id = p_payment_order_id, updated_at = now()
       WHERE id = r.id;
      v_to := 'active';
    ELSIF p_outcome = 'failed' AND r.state = 'awaiting_payment' THEN
      v_to := 'awaiting_payment';
    ELSIF p_outcome = 'refunded' AND r.state IN ('rejected','cancelled','active','paused') THEN
      UPDATE vyapar_commercial.promotions SET state = 'refunded', updated_at = now() WHERE id = r.id;
      v_to := 'refunded';
    ELSE
      RETURN;
    END IF;
    INSERT INTO vyapar_commercial.commercial_order_history (order_kind, order_id, from_state, to_state, reason)
    VALUES ('promotion', r.id, r.state, v_to, 'payment_' || p_outcome);
    RETURN QUERY SELECT r.owner_id, r.state, v_to, v_ends;

  ELSIF p_kind = 'entitlement' THEN
    SELECT * INTO en FROM vyapar_commercial.entitlements WHERE id = p_ref_id FOR UPDATE;
    IF NOT FOUND THEN RETURN; END IF;
    IF p_outcome = 'succeeded' AND en.state IN ('awaiting_payment','active','paused') THEN
      SELECT duration_days INTO v_days FROM vyapar_commercial.products WHERE id = en.product_id AND version = en.product_version;
      -- a first payment starts the period now; a renewal extends from the later of (renews_at, now)
      v_ends := greatest(coalesce(en.renews_at, now()), now()) + make_interval(days => coalesce(v_days, 30));
      UPDATE vyapar_commercial.entitlements
         SET state = 'active', starts_at = coalesce(starts_at, now()), renews_at = v_ends,
             grace_until = NULL, renewal_reminder_at = NULL, renewal_reminder_acked_at = NULL,
             payment_order_id = p_payment_order_id, updated_at = now()
       WHERE id = en.id;
      v_to := 'active';
    ELSIF p_outcome = 'failed' AND en.state = 'awaiting_payment' THEN
      v_to := 'awaiting_payment';
      v_ends := en.renews_at;
    ELSIF p_outcome = 'refunded' AND en.state IN ('active','paused','cancelled','completed') THEN
      UPDATE vyapar_commercial.entitlements SET state = 'refunded', updated_at = now() WHERE id = en.id;
      v_to := 'refunded';
      v_ends := en.renews_at;
    ELSE
      RETURN;
    END IF;
    INSERT INTO vyapar_commercial.commercial_order_history (order_kind, order_id, from_state, to_state, reason)
    VALUES ('entitlement', en.id, en.state, v_to, 'payment_' || p_outcome);
    RETURN QUERY SELECT en.owner_id, en.state, v_to, v_ends;

  ELSIF p_kind = 'campaign' THEN
    SELECT * INTO c FROM vyapar_commercial.campaigns WHERE id = p_ref_id FOR UPDATE;
    IF NOT FOUND THEN RETURN; END IF;
    IF p_outcome = 'succeeded' AND c.state = 'awaiting_payment' THEN
      UPDATE vyapar_commercial.campaigns SET state = 'active', payment_order_id = p_payment_order_id, updated_at = now() WHERE id = c.id;
      -- [TR035] each item runs as a real boost with the campaign's own window
      UPDATE vyapar_commercial.promotions
         SET state = 'active', starts_at = greatest(c.starts_at, now()), ends_at = c.ends_at, updated_at = now()
       WHERE campaign_id = c.id AND state = 'awaiting_payment';
      INSERT INTO vyapar_commercial.commercial_order_history (order_kind, order_id, from_state, to_state, reason)
      SELECT 'promotion', p.id, 'awaiting_payment', 'active', 'campaign_payment_succeeded'
        FROM vyapar_commercial.promotions p WHERE p.campaign_id = c.id AND p.state = 'active';
      v_to := 'active';
      v_ends := c.ends_at;
    ELSIF p_outcome = 'failed' AND c.state = 'awaiting_payment' THEN
      v_to := 'awaiting_payment';
      v_ends := c.ends_at;
    ELSIF p_outcome = 'refunded' AND c.state IN ('active','awaiting_payment','cancelled') THEN
      UPDATE vyapar_commercial.campaigns SET state = 'refunded', updated_at = now() WHERE id = c.id;
      UPDATE vyapar_commercial.promotions SET state = 'cancelled', updated_at = now() WHERE campaign_id = c.id AND state IN ('awaiting_payment','active');
      v_to := 'refunded';
      v_ends := c.ends_at;
    ELSE
      RETURN;
    END IF;
    RETURN QUERY SELECT c.owner_id, c.state, v_to, v_ends;

  ELSIF p_kind = 'post_credits' THEN
    SELECT * INTO pc FROM vyapar_commercial.post_credit_orders WHERE id = p_ref_id FOR UPDATE;
    IF NOT FOUND THEN RETURN; END IF;
    IF p_outcome = 'succeeded' AND pc.state = 'awaiting_payment' THEN
      v_to := 'active';
    ELSIF p_outcome = 'failed' AND pc.state = 'awaiting_payment' THEN
      v_to := 'awaiting_payment';
    ELSIF p_outcome = 'refunded' AND pc.state = 'active' THEN
      v_to := 'refunded';  -- what is left of the pack goes; posts already made stay
    ELSE
      RETURN;
    END IF;
    UPDATE vyapar_commercial.post_credit_orders
       SET state = v_to, payment_order_id = p_payment_order_id, updated_at = now() WHERE id = pc.id;
    RETURN QUERY SELECT pc.owner_id, pc.state, v_to, NULL::timestamptz;
  END IF;
END;
$$;
