/* A photograph, at the size the screen needs: the stock set has an 800px and a 1600px file; uploads have one. */
import { resolveMediaUrl } from '@/lib/api';
import { focusOf } from '@/lib/photos';

export default function Photo({ src, sizes = '80vw', eager = false }: { src: string | null | undefined; sizes?: string; eager?: boolean }) {
  const url = resolveMediaUrl(src ?? null);
  if (!url) return null;
  const set = src?.startsWith('/assets/covers/') ? `${url.replace(/\.webp$/, '-sm.webp')} 800w, ${url} 1600w` : undefined;
  return <img src={url} srcSet={set} sizes={set && sizes} alt="" style={{ objectPosition: focusOf(src) }} loading={eager ? 'eager' : 'lazy'} fetchPriority={eager ? 'high' : undefined} decoding="async" />;
}
