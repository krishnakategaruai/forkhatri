/* A circle's cover, the same everywhere it appears: the organiser's photograph, or a photograph of what the circle
 * does until they add one (lib/photos.ts). Nothing is printed over it. */

import Photo from '@/components/Photo';
import { circlePhoto } from '@/lib/photos';

export default function CircleCover({ name, coverUrl, topic, variant }: { name: string; coverUrl?: string | null; topic?: string | null; variant: 'card' | 'tile' | 'hero' }) {
  return <div className={`ccv ccv--${variant}`}><Photo src={circlePhoto({ name, cover_url: coverUrl, topic })} sizes={variant === 'hero' ? '100vw' : variant === 'tile' ? '120px' : '90vw'} eager={variant === 'hero'} /></div>;
}
