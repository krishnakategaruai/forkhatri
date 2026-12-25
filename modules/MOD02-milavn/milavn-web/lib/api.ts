import type { Batch, Schedule } from '@/lib/classes';
/* Thin REST/JSON client for the Milavn service (ADR-014).
 *
 * Every call carries the acting member (dev stand-in for the ForKhatri
 * platform session — see lib/identity.tsx) and the resolved UI language.
 * Client-queueable mutations send an Idempotency-Key (TR-CROSSCUT-01). */

import { withBasePath } from './base-path';
import { withSmallerPhotos } from './smaller-photo';

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? 'http://localhost:8001';

export class ApiError extends Error {
  status: number;
  detail: unknown;
  constructor(status: number, detail: unknown) {
    super(typeof detail === 'string' ? detail : (detail as { message?: string })?.message ?? `HTTP ${status}`);
    this.status = status;
    this.detail = detail;
  }
}

let language = 'en';
export function setApiLanguage(lang: string) { language = lang; }

/* Fired when the API says the ForKhatri session is gone (401), so the identity
 * provider can drop the member and the shell can send them to the entrance. */
export const UNAUTHORIZED_EVENT = 'milavn:unauthorized';

export function newIdempotencyKey(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
}

type Opts = { method?: string; body?: unknown; idempotent?: boolean; form?: FormData; signal?: AbortSignal };

export async function api<T = unknown>(path: string, opts: Opts = {}): Promise<T> {
  const headers: Record<string, string> = { 'X-Milavn-Language': language };
  if (opts.body !== undefined) headers['Content-Type'] = 'application/json';
  if (opts.idempotent) headers['Idempotency-Key'] = newIdempotencyKey();
  const res = await fetch(`${API_BASE}${path}`, {
    method: opts.method ?? (opts.body !== undefined || opts.form ? 'POST' : 'GET'),
    headers,
    body: opts.form ? await withSmallerPhotos(opts.form) : (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
    signal: opts.signal,
    cache: 'no-store',
    // The member is the ForKhatri session cookie (TR16) — never a header this client sets.
    credentials: 'include',
  });
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  let data: { detail?: unknown } | null = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = null; }
  if (res.status === 401 && typeof window !== 'undefined') window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
  if (!res.ok) throw new ApiError(res.status, data?.detail ?? data);
  return data as unknown as T;
}

export function resolveMediaUrl(path: string | null | undefined): string | null {
  if (!path) return null;
  if (path.startsWith('http')) return path;
  if (path.startsWith('/media/')) return `${API_BASE}${path}`;
  // Milavn's own photographs also exist as WebP, about a quarter lighter; the .jpg names stay for shared links.
  return withBasePath(path.startsWith('/assets/covers/') ? path.replace(/\.jpg$/, '.webp') : path); // /assets/... served by this web app (under its zone prefix)
}

/* ---------- Types (mirror the API's card contract, FR006) ---------- */
export type Card = {
  id: string; slug: string; title: string; intent_category: string; category_label: string;
  time_start: string; time_end: string | null; location_label: string; distance_label: string | null;
  host_member_id: string; host_name: string; host_avatar: string | null;
  going_count: number; interested_count: number; capacity: number | null; spots_left: number | null;
  trust_level: string; trust_label: string; trust_positive: boolean;
  why_reason: string; why_factor: string; viewer_status: string | null;
  cover_image_url: string | null; visibility_scope: string; circle_id: string | null;
  high_risk: boolean; status: string; is_recurring: boolean; lat: number | null; lng: number | null;
  price_paise?: number | null; // FR102: null = free
  audience_tags?: string[]; food_tags?: string[]; // FR110: who it's for, food and drink
  event_format?: string | null; // [054] workshop | webinar | tournament ... (labels: evt.format.*)
  listed_by?: string | null; // [060] an outside event: who listed it
  ticket_url?: string | null; // [060]
  price_note?: string | null; // [060]
  daily_hours?: string | null; // [060]
  featured?: boolean; // [060] a main event of the day
  matches_interest?: boolean; // the member's own interests name this plan
  schedule?: Schedule | null; // a course on set days (lib/classes.ts)
  batches?: Batch[]; // the Classes page: the same class at other times
  intro?: { photos: string[]; voice: string | null; video: string | null } | null; // the host's photos, voice note and video
};

export type Profile = {
  member_id: string; locality_city: string; locality_zone: string | null; locality_locality: string | null;
  locality_state?: string | null; locality_lat?: number | null; locality_lng?: number | null;
  language_preference: string; interests: string[]; interest_labels: string[]; bio: string | null; photo_url: string | null;
};

export type Identity = { member_id: string; display_name: string; handle: string; avatar: string | null; scopes: string[] };

export type Circle = {
  id: string; name: string; circle_type: string; type_label: string; description: string | null;
  created_by_member_id: string; created_at: string; member_count: number; viewer_role: string | null; is_open: boolean;
  locality_city?: string | null; locality_locality?: string | null; locality_label?: string | null; near_you?: boolean;
  topic?: string | null; // shared interest tag
  cover_url?: string | null; // organizer-uploaded cover photo
  kind_label?: string | null; women_only?: boolean; // [050] the creator's own kind label; women-only groups
  starts_on?: string | null; ends_on?: string | null;
  faces?: { member_id: string; display_name: string; avatar: string | null }[]; // your circles only: a few members' faces
};

export type AroundYou = {
  today: Card[]; tomorrow: Card[]; weekend: Card[]; later: Card[]; circles: { id: string; name: string; circle_type: string; member_count: number }[]; viewer_locality: string;
  // [Q5 2026-10-06] Only when the member's own city is quiet: labelled nearby-city and online events.
  viewer_city?: string | null; quiet?: boolean; nearby?: Card[]; online?: Card[];
};

export const getProfile = () => api<Profile | null>('/profile/me');
export const getAroundYou = () => api<AroundYou>('/discovery/around-you');
export const getIdentity = () => api<Identity>('/identity/me');
export const getDevMembers = () => api<Identity[]>('/identity/dev/members');
// The phone header and the wide-screen bar both show the bell; asked at the same moment, they share one answer.
let unreadAsk: Promise<{ unread: number }> | null = null;
export const getUnread = () => {
  unreadAsk ??= api<{ unread: number }>('/notifications/unread-count').finally(() => { setTimeout(() => { unreadAsk = null; }, 500); });
  return unreadAsk;
};

/* A post on a circle's board. */
export type Post = {
  id: string; member_id: string; display_name: string; avatar: string | null; body: string; created_at: string; mine: boolean;
  photo_url: string | null; doc_url: string | null; doc_name: string | null;
  // [053] Every photo and file on the post.
  photos?: string[]; docs?: { url: string; name: string | null; size: number | null }[];
  // [049] Announcements (organizers' voice, react-only), pins, reactions and one level of comments.
  is_announcement?: boolean; pinned?: boolean; reactions?: Record<string, string[]>; comments?: PostComment[];
};
export type PostComment = { id: string; member_id: string; display_name: string; avatar: string | null; body: string; created_at: string; mine: boolean };
