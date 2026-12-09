-- 059 - Women-only groups approve each person who joins (FUNCTION-CHALLENGES ML-3, 2026-12-09).
-- A women-only group rests on each person's own answer, which a database cannot check; so
-- the organiser also approves every joiner. Existing women-only groups are brought in line.
UPDATE milavn_circle.circle SET join_policy = 'approval', updated_at = now()
 WHERE women_only AND join_policy <> 'approval';
