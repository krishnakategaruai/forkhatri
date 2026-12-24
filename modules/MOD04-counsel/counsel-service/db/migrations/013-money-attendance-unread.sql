-- Trust and money hardening (critique C4 / C5, gaps G-03 / G-04), plus unread counts (T18).
SET search_path TO counsel, public;

-- A payout the gateway has accepted but not confirmed is "processing": never shown as paid
-- until the provider says so, and put back to "eligible" if it fails.
ALTER TABLE booking  DROP CONSTRAINT IF EXISTS booking_payout_status_check;
ALTER TABLE booking  ADD  CONSTRAINT booking_payout_status_check  CHECK (payout_status IN ('none','eligible','processing','paid'));
ALTER TABLE purchase DROP CONSTRAINT IF EXISTS purchase_payout_status_check;
ALTER TABLE purchase ADD  CONSTRAINT purchase_payout_status_check CHECK (payout_status IN ('none','eligible','processing','paid'));
ALTER TABLE purchase ADD COLUMN IF NOT EXISTS payout_id uuid;

-- opened_by NULL: opened by Counsel itself, because nothing shows the consultation took place.
ALTER TABLE dispute ALTER COLUMN opened_by DROP NOT NULL;

-- Two reviews of the same thing at once must not both be open.
CREATE UNIQUE INDEX IF NOT EXISTS dispute_one_open_uidx ON dispute(booking_id) WHERE status = 'open';

-- How far each person has read a booking's conversation.
CREATE TABLE IF NOT EXISTS message_read (
  booking_id      uuid NOT NULL REFERENCES booking(id) ON DELETE CASCADE,
  member_id       uuid NOT NULL,
  last_message_id bigint NOT NULL DEFAULT 0,
  PRIMARY KEY (booking_id, member_id)
);

CREATE INDEX IF NOT EXISTS session_event_booking_idx ON session_event(booking_id, at);
CREATE INDEX IF NOT EXISTS payment_ref_idx  ON payment(external_ref);
CREATE INDEX IF NOT EXISTS purchase_ref_idx ON purchase(external_ref);
CREATE INDEX IF NOT EXISTS payout_ref_idx   ON payout(external_ref);
CREATE INDEX IF NOT EXISTS booking_live_idx ON booking(status, starts_at) WHERE status IN ('pending_payment','confirmed','in_progress');

GRANT SELECT, INSERT, UPDATE, DELETE ON message_read TO counsel_app;
