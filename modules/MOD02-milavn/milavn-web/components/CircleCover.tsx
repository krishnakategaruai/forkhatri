'use client';

/* A circle's cover, the same everywhere it appears (list card, rail tile, page hero).
 * Design brief 2026-09-28 (critique agent): real photos lead, never initials on a gradient.
 *   1. the organizer's cover photo;
 *   2. for someone inside the circle, a 2×2 mosaic of members' faces (organizer first) —
 *      member lists are members-only, so non-members never get this;
 *   3. the circle's own cloth (lib/art.ts) with its emoji: safe for anyone, never a grey box. */

import Print, { Medal } from '@/components/Print';
import { resolveMediaUrl } from '@/lib/api';
import { artOf, dyeVars } from '@/lib/art';
import { circleEmoji } from '@/lib/circle-emoji';

type Face = { member_id: string; display_name: string; avatar: string | null };

/** Which cover a circle gets — lets a card drop its media block when the cover would only repeat its own text. */
export function coverKind(coverUrl?: string | null, faces?: Face[]): 'photo' | 'mosaic' | 'print' {
  if (coverUrl) return 'photo';
  return (faces ?? []).filter((f) => f.avatar).length >= 3 ? 'mosaic' : 'print';
}

export default function CircleCover({
  name, coverUrl, faces, caption, variant, emoji, seed,
}: {
  emoji?: string | null;
  seed?: string; // the circle's id: its cloth is worked out from it
  name: string;
  coverUrl?: string | null;
  faces?: Face[];
  caption?: string | null;
  variant: 'card' | 'tile' | 'hero';
}) {
  const cls = `ccv ccv--${variant}`;
  if (coverUrl) {
    return <div className={cls}><img className="ccv__img" src={resolveMediaUrl(coverUrl) ?? ''} alt="" loading={variant === 'hero' ? 'eager' : 'lazy'} /></div>;
  }
  const withPhotos = (faces ?? []).filter((f) => f.avatar).slice(0, 4);
  if (withPhotos.length >= 3) {
    return (
      <div className={`${cls} ccv__mosaic ccv__mosaic--${withPhotos.length}`} aria-hidden="true">
        {withPhotos.map((f) => <img key={f.member_id} src={resolveMediaUrl(f.avatar) ?? ''} alt="" loading="lazy" />)}
      </div>
    );
  }
  return (
    <div className={`${cls} ccv__print`} aria-hidden="true" style={dyeVars(artOf(seed ?? name).dye)}>
      <Print seed={seed ?? name} scale={variant === 'tile' ? 0.6 : 1} />
      <Medal emoji={emoji ?? circleEmoji({ name, circle_type: caption ?? '' }) ?? '🤝'} />
    </div>
  );
}
