-- Moving a booking instead of cancelling it (T17).
SET search_path TO counsel, public;

-- The client may move a booking once, free. moved_at says it has been used, moved_from is the time it had.
ALTER TABLE booking ADD COLUMN IF NOT EXISTS moved_at   timestamptz;
ALTER TABLE booking ADD COLUMN IF NOT EXISTS moved_from timestamptz;
-- What cancelling would have returned at the moment it was moved. A later cancellation never returns
-- more, so moving a booking and then cancelling it is not a way around the late charge.
ALTER TABLE booking ADD COLUMN IF NOT EXISTS refund_cap_percent int CHECK (refund_cap_percent BETWEEN 0 AND 100);
