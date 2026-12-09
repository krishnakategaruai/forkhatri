-- 057 - A shared topic for events and circles: a tag from the interest list, or the creator's own words
-- as 'other:<words>'. Optional; existing rows keep NULL. Safe to run twice.
ALTER TABLE milavn_activity.occurrence ADD COLUMN IF NOT EXISTS topic text;
ALTER TABLE milavn_circle.circle ADD COLUMN IF NOT EXISTS topic text;
DO $$ BEGIN
  ALTER TABLE milavn_activity.occurrence ADD CONSTRAINT occurrence_topic_length CHECK (topic IS NULL OR char_length(topic) <= 46);
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN
  ALTER TABLE milavn_circle.circle ADD CONSTRAINT circle_topic_length CHECK (topic IS NULL OR char_length(topic) <= 46);
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
