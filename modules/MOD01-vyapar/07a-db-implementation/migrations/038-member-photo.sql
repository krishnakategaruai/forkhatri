-- 038: a member's own photo (24 Dec 2026). One small picture per member, kept
-- in the database so it survives a redeploy (a serverless host has no disk of
-- its own). `id` is the public, unguessable address and changes with every new
-- photo, so an old address stops working at once; listings.image_url holds
-- "/v1/photos/<id>". Goes with the member (erase_member deletes the member row).
-- Additive and safe to run again.
CREATE TABLE IF NOT EXISTS vyapar_identity.member_photos (
  member_id  text PRIMARY KEY REFERENCES vyapar_identity.members(id) ON DELETE CASCADE,
  id         uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
  mime       text NOT NULL CHECK (mime IN ('image/jpeg', 'image/png', 'image/webp')),
  bytes      bytea NOT NULL CHECK (octet_length(bytes) BETWEEN 100 AND 409600),
  created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE vyapar_identity.member_photos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS member_photos_read ON vyapar_identity.member_photos;
CREATE POLICY member_photos_read ON vyapar_identity.member_photos FOR SELECT USING (true);
DROP POLICY IF EXISTS member_photos_own ON vyapar_identity.member_photos;
CREATE POLICY member_photos_own ON vyapar_identity.member_photos
  USING (member_id = current_setting('vyapar.authz_context', true))
  WITH CHECK (member_id = current_setting('vyapar.authz_context', true));
GRANT SELECT, INSERT, UPDATE, DELETE ON vyapar_identity.member_photos TO vyapar_app;
