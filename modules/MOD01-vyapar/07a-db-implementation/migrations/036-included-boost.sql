-- [FR79, owner 2026-12-09] A Workspace plan includes one 3-day boost each plan
-- month. Same rules as a bought one: labelled, only to people it fits, same
-- eligibility. It is worth nothing in money, so cancelling it gives no credit.
-- Traces to: BR10, BR11, FR30, FR33, FR79
ALTER TABLE vyapar_commercial.products ADD COLUMN IF NOT EXISTS included_boosts int CHECK (included_boosts IS NULL OR included_boosts BETWEEN 1 AND 100);
COMMENT ON COLUMN vyapar_commercial.products.included_boosts IS '[FR79] workspace: 3-day boosts included each plan month. NULL otherwise.';
UPDATE vyapar_commercial.products SET included_boosts = 1 WHERE kind = 'workspace' AND included_boosts IS NULL;
ALTER TABLE vyapar_commercial.promotions ADD COLUMN IF NOT EXISTS entitlement_id uuid REFERENCES vyapar_commercial.entitlements(id) ON DELETE SET NULL;
COMMENT ON COLUMN vyapar_commercial.promotions.entitlement_id IS '[FR79] Set when a plan paid for this boost.';
CREATE INDEX IF NOT EXISTS promotions_entitlement_idx ON vyapar_commercial.promotions (entitlement_id) WHERE entitlement_id IS NOT NULL;

-- Included boosts the caller can use now: plans they own or work under.
CREATE OR REPLACE FUNCTION vyapar_commercial.included_boosts()
RETURNS TABLE(entitlement_id uuid, granted int, used int, resets_at timestamptz)
LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path = vyapar_commercial, pg_temp AS $$
  SELECT e.id, p.included_boosts,
         (SELECT count(*)::int FROM vyapar_commercial.promotions b
           WHERE b.entitlement_id = e.id AND b.starts_at >= e.starts_at + make_interval(months => k.n)),
         e.starts_at + make_interval(months => k.n + 1)
    FROM vyapar_commercial.entitlements e
    JOIN vyapar_commercial.products p ON p.id = e.product_id AND p.version = e.product_version AND p.included_boosts IS NOT NULL
    CROSS JOIN LATERAL (SELECT (extract(year FROM age(now(), e.starts_at)) * 12 + extract(month FROM age(now(), e.starts_at)))::int AS n) k
   WHERE e.state = 'active' AND e.starts_at IS NOT NULL
     AND (e.owner_id = current_setting('vyapar.authz_context', true) OR vyapar_commercial.is_workspace_collaborator(e.listing_id))
   ORDER BY e.starts_at;
$$;
REVOKE ALL ON FUNCTION vyapar_commercial.included_boosts() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION vyapar_commercial.included_boosts() TO vyapar_app;

-- Starts the caller's own draft as an included boost. False when none is left or
-- the draft is not the 3-day pack. The plan row is locked before counting.
CREATE OR REPLACE FUNCTION vyapar_commercial.use_included_boost(p_promotion_id uuid)
RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = vyapar_commercial, pg_temp AS $$
DECLARE
  v_me text := current_setting('vyapar.authz_context', true);
  b vyapar_commercial.promotions%ROWTYPE;
  s record;
BEGIN
  SELECT * INTO b FROM vyapar_commercial.promotions WHERE id = p_promotion_id AND owner_id = v_me FOR UPDATE;
  IF NOT FOUND OR b.state <> 'draft' OR b.product_id <> 'boost_3d' OR b.duration_days IS NOT NULL THEN RETURN false; END IF;
  PERFORM 1 FROM vyapar_commercial.entitlements e
    WHERE e.state = 'active' AND (e.owner_id = v_me OR vyapar_commercial.is_workspace_collaborator(e.listing_id)) ORDER BY e.id FOR UPDATE;
  FOR s IN SELECT * FROM vyapar_commercial.included_boosts() LOOP
    IF s.used < s.granted THEN
      UPDATE vyapar_commercial.promotions
         SET state = 'active', starts_at = now(), ends_at = now() + interval '3 days', price_paise = 0, tax_paise = 0,
             entitlement_id = s.entitlement_id, updated_at = now() WHERE id = b.id;
      INSERT INTO vyapar_commercial.commercial_order_history (order_kind, order_id, from_state, to_state, reason)
      VALUES ('promotion', b.id, 'draft', 'active', 'included_in_plan');
      RETURN true;
    END IF;
  END LOOP;
  RETURN false;
END;
$$;
REVOKE ALL ON FUNCTION vyapar_commercial.use_included_boost(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION vyapar_commercial.use_included_boost(uuid) TO vyapar_app;
