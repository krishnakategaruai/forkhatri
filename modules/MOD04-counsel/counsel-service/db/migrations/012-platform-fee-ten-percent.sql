SET search_path TO counsel, public;
-- 2026-12-09 revenue decision: the consultant pays 10% (the old 2% was below the payment gateway's own cost).
-- The fee is already taken out of the consultant's price; the seeker pays only the listed price.
-- Bookings already made keep the fee snapshotted on them.
INSERT INTO platform_setting (key, value) VALUES ('platform_fee_percent', '10')
ON CONFLICT (key) DO UPDATE SET value = '10' WHERE platform_setting.value = '2';
