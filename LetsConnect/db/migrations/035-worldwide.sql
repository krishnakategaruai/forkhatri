-- 035 - Worldwide. A currency on everything that states a price. Amounts stay integers in
-- hundredths of the main unit (see service/app/money.py). A post keeps the
-- currency it was written in; nothing is converted.
ALTER TABLE letsconnect_opportunities.opportunities ADD COLUMN IF NOT EXISTS currency char(3) NOT NULL DEFAULT 'USD';
ALTER TABLE letsconnect_listings.listing_packages   ADD COLUMN IF NOT EXISTS currency char(3) NOT NULL DEFAULT 'USD';

ALTER TABLE letsconnect_contracts.contracts ALTER COLUMN currency SET DEFAULT 'USD';
ALTER TABLE letsconnect_contracts.contracts DROP CONSTRAINT IF EXISTS contracts_currency_check;
ALTER TABLE letsconnect_contracts.contracts ADD CONSTRAINT contracts_currency_check CHECK (currency ~ '^[A-Z]{3}$');
ALTER TABLE letsconnect_payments.payment_orders ALTER COLUMN currency SET DEFAULT 'USD';

-- A member's currency, readable by the other side of a contract (members RLS
-- hides the rest of the row).
CREATE OR REPLACE FUNCTION letsconnect_identity.currency_of(p_member_id text)
RETURNS text LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_identity, pg_temp AS $$
  SELECT currency::text FROM letsconnect_identity.members WHERE id = p_member_id;
$$;
REVOKE ALL ON FUNCTION letsconnect_identity.currency_of(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_identity.currency_of(text) TO letsconnect_app;

-- Only the time zone of the people whose posts are on screen.
CREATE OR REPLACE FUNCTION letsconnect_identity.timezones_of(p_ids text[])
RETURNS TABLE (id text, timezone text) LANGUAGE sql STABLE SECURITY DEFINER SET search_path = letsconnect_identity, pg_temp AS $$
  SELECT m.id, m.timezone FROM letsconnect_identity.members m WHERE m.id = ANY(p_ids) AND m.deleted_at IS NULL;
$$;
REVOKE ALL ON FUNCTION letsconnect_identity.timezones_of(text[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION letsconnect_identity.timezones_of(text[]) TO letsconnect_app;
