'use client';

/* Map mode (FR005 · UX05/UI05): simple pin-per-activity map at approximate
 * locality centroids (FR038), muted base tiles, accent pins, tap -> preview
 * sheet. Tile provider is config-swappable (TR03: MapTiler placeholder;
 * OpenStreetMap tiles for development).
 * [2026-12-19 owner] Each pin is the plan's own photo (or its category emoji), tilted a little like a
 * stack of prints; the chosen one grows with an amber edge. */

import { useEffect, useRef } from 'react';
import type { Map as LeafletMap } from 'leaflet';
import 'leaflet/dist/leaflet.css';

import { CATEGORY_EMOJI } from '@/components/CategoryIcon';
import { resolveMediaUrl, type Card } from '@/lib/api';

const esc = (v: string) => v.replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch] as string);

const TILE_URL = process.env.NEXT_PUBLIC_MAP_TILE_URL ?? 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
const TILE_ATTR = process.env.NEXT_PUBLIC_MAP_TILE_ATTR ?? '&copy; OpenStreetMap contributors';

export default function MapView({ cards, onSelect, selectedId = null, height = '58vh', minHeight = 360, label = 'Map of activities' }: {
  cards: Card[]; onSelect: (c: Card) => void; selectedId?: string | null; height?: string | number; minHeight?: number; label?: string;
}) {
  const fitted = useRef('');
  const ref = useRef<HTMLDivElement>(null);
  const mapRef = useRef<LeafletMap | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const L = (await import('leaflet')).default;
      if (cancelled || !ref.current || mapRef.current) return;
      const map = L.map(ref.current, { zoomControl: false, attributionControl: true }).setView([17.43, 78.42], 11);
      L.tileLayer(TILE_URL, { attribution: TILE_ATTR, maxZoom: 18, className: 'muted-tiles' }).addTo(map);
      L.control.zoom({ position: 'bottomright' }).addTo(map);
      mapRef.current = map;
      renderPins(L, map);
    })();
    return () => { cancelled = true; mapRef.current?.remove(); mapRef.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    (async () => {
      const L = (await import('leaflet')).default;
      if (mapRef.current) renderPins(L, mapRef.current);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cards, selectedId]);

  function renderPins(L: typeof import('leaflet'), map: LeafletMap) {
    map.eachLayer((layer) => { if ((layer as { _milavnPin?: boolean })._milavnPin) map.removeLayer(layer); });
    const pts: [number, number][] = [];
    // Plans at the same place (a locality centroid, FR038) share one pin: it shows the chosen plan's photo
    // (or the first), "+N" for the rest, and each tap moves to the next plan at that place.
    const groups = new Map<string, Card[]>();
    cards.forEach((c) => {
      if (c.lat === null || c.lng === null) return;
      const key = `${c.lat},${c.lng}`;
      groups.set(key, [...(groups.get(key) ?? []), c]);
    });
    let n = 0;
    groups.forEach((group) => {
      n += 1;
      const picked = group.findIndex((c) => c.id === selectedId);
      const c = group[Math.max(0, picked)];
      const on = picked >= 0;
      const size = on ? 64 : 50;
      const cover = resolveMediaUrl(c.cover_image_url);
      const face = cover ? `<img src="${esc(cover)}" alt="" />` : `<span>${(c.intent_category && CATEGORY_EMOJI[c.intent_category]) || '✨'}</span>`;
      const more = group.length > 1 ? `<b class="ppin__more">+${group.length - 1}</b>` : '';
      const tilt = ((n * 37) % 11) - 5;
      const icon = L.divIcon({ className: '', html: `<div class="ppin${on ? ' ppin--on' : ''}" style="--tilt:${tilt}deg">${face}</div>${more}`, iconSize: [size, size], iconAnchor: [size / 2, size / 2] });
      const m = L.marker([c.lat as number, c.lng as number], { icon, title: c.title, zIndexOffset: on ? 1000 : 0 }) as import('leaflet').Marker & { _milavnPin?: boolean };
      m._milavnPin = true;
      m.on('click', () => onSelect(on ? group[(picked + 1) % group.length] : c));
      m.addTo(map);
      pts.push([c.lat as number, c.lng as number]);
    });
    // Fit once per set of plans; choosing a pin must not move the map under the finger.
    const key = cards.map((c) => c.id).join(',');
    if (pts.length && fitted.current !== key) { map.fitBounds(pts, { padding: [40, 40], maxZoom: 13 }); fitted.current = key; }
  }

  // Explicit size: a flex child inside `.screen` must never collapse the map to 0px.
  return <div ref={ref} className="map" style={{ height, minHeight, flex: 'none' }} role="region" aria-label={label} />;
}
