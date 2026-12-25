/* [DEC-V1-038] What waits on this person, in one place for the popup and Home.
 *
 * A match needs both candidates' own yes. So a request waits on:
 *   - the candidate asked, until they answer (a parent liking it does not answer it);
 *   - a parent or guardian of the candidate asked, until one of them likes it;
 *   - a candidate whose family sent a request for them, until they agree. */

import { listIncoming, listToConfirm, type Connection, type PersonCard } from './connections';
import { switchContext } from './activeContext';
import { relationKey, type CircleContext, type Contexts } from './homeCircle';

export type Decision = {
  request: Connection;
  /** The other person, who the decision is about. */
  personId: string;
  person: PersonCard | null;
  /** My family sent this for me; I have not said yes. */
  confirm: boolean;
  /** The search it belongs to; absent when it is the reader's own. */
  circle?: CircleContext;
  forCandidate?: string;
  forName?: string;
  asRelationKey?: string;
};

/** Open the profile in the search the decision belongs to: a mother of two reads
 *  the request for Priya as Priya's mother, even while Meera's search was open. */
export function openSearchOf(d: Decision): void {
  switchContext(d.circle ? { kind: 'family', circle: d.circle } : { kind: 'self' });
}

const DECIDED = 'mangaly:decided';

/** An answer given in the popup also leaves Home's "Your turn". */
export function announceDecided(requestId: string): void {
  window.dispatchEvent(new CustomEvent(DECIDED, { detail: requestId }));
}

export function onDecided(handle: (requestId: string) => void): () => void {
  const listener = (e: Event) => handle((e as CustomEvent<string>).detail);
  window.addEventListener(DECIDED, listener);
  return () => window.removeEventListener(DECIDED, listener);
}

export async function listDecisions(contexts: Contexts | null, ownProfile: boolean): Promise<Decision[]> {
  const jobs: Promise<Decision[]>[] = [];
  if (ownProfile) {
    jobs.push(
      listIncoming().then((rows) =>
        rows
          .filter((r) => !r.target_yes)
          .map((r) => ({ request: r, personId: r.subject_account_id, person: r.subject ?? null, confirm: false }))
      ),
      listToConfirm().then((rows) =>
        rows.map((r) => ({ request: r, personId: r.target_account_id, person: r.target ?? null, confirm: true }))
      )
    );
  }
  for (const c of contexts?.circles ?? []) {
    if (!c.can_answer) continue;
    jobs.push(
      listIncoming(c.candidate_account_id).then((rows) =>
        rows
          .filter((r) => !r.target_yes && !r.family_liked)
          .map((r) => ({
            request: r,
            personId: r.subject_account_id,
            person: r.subject ?? null,
            confirm: false,
            circle: c,
            forCandidate: c.candidate_account_id,
            forName: c.candidate_name,
            asRelationKey: relationKey(c.relation, c.relationship_type),
          }))
      )
    );
  }
  const all = (await Promise.all(jobs.map((j) => j.catch(() => [] as Decision[])))).flat();
  return all.filter((d) => d.request.status === 'pending');
}
