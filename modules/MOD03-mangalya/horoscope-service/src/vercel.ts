import { createHmac } from 'node:crypto';

import { createHandler } from './api/http.ts';
import { HoroscopeService } from './application/HoroscopeService.ts';
import { InMemoryHoroscopeStore, OwnersOnlyAccessPolicy } from './application/memory.ts';
import { createDefaultEngine } from './index.ts';

/* Vercel entry point (deploy/vercel/README.md). Reached only through
 * mangaly-service's private binding. The token is worked out from FK_SECRET the
 * same way deploy/vercel/common.py does it for mangaly-service. */

const secret = process.env.FK_SECRET ?? '';
if (secret.length < 32) throw new Error('FK_SECRET must be set (at least 32 characters).');
const token = createHmac('sha256', secret).update('horoscope').digest('hex');

const log = (entry: Record<string, string | number>) => console.log(JSON.stringify({ at: new Date().toISOString(), ...entry }));
const engine = createDefaultEngine();
const service = new HoroscopeService({
  engine,
  store: new InMemoryHoroscopeStore(),
  policy: new OwnersOnlyAccessPolicy(),
  audit: { record: (e) => log({ audit: e.action, viewer: e.viewerAccountId, subjects: e.subjectIds.join(','), outcome: e.outcome }) },
});

export default createHandler(service, token, log, engine);
