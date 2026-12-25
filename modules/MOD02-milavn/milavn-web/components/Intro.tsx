'use client';

/* "Meet your teacher" / "Introduction": the host's short video, voice note and photos on a plan's page. The host adds
 * them here, by choosing a file or recording in the app, which keeps each one under the 4 MB the hosting accepts. */

import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

import Reel from '@/components/Reel';
import { api, ApiError, resolveMediaUrl } from '@/lib/api';

type Found = { photos: string[]; voice: string | null; video: string | null; source: string; can_edit: boolean };
const LIMIT = 4 * 1024 * 1024;
const SECONDS = { video: 30, voice: 60 } as const;
const pick = (types: string[]) => types.find((m) => typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported(m));

export default function Intro({ eventId, ended, say }: { eventId: string; ended: boolean; say: (m: string) => void }) {
  const { t } = useTranslation();
  const [found, setFound] = useState<Found | null>(null);
  const [busy, setBusy] = useState(false);
  const [rec, setRec] = useState<{ kind: 'video' | 'voice'; left: number } | null>(null);
  const [big, setBig] = useState<string | null>(null);
  const live = useRef<HTMLVideoElement>(null);
  const stopper = useRef<() => void>(() => undefined); // abandon the recording (leaving the page)
  const finish = useRef<() => void>(() => undefined); // end it and send it

  const load = useCallback(() => { api<Found>(`/occurrences/${eventId}/intro`).then(setFound).catch(() => setFound(null)); }, [eventId]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => () => stopper.current(), []);

  const upload = async (kind: 'photo' | 'video' | 'voice', files: File[]) => {
    setBusy(true);
    try {
      for (const file of files) {
        // Photos are made smaller on the way out; video and sound are sent as they are.
        if (kind !== 'photo' && file.size > LIMIT) { say(t('intro.tooBig')); continue; }
        const form = new FormData(); form.append('kind', kind); form.append('upload', file);
        await api(`/occurrences/${eventId}/intro`, { form });
      }
      load();
    } catch (e) { say(e instanceof ApiError ? e.message : t('state.error')); }
    finally { setBusy(false); }
  };

  const remove = async (url: string) => {
    try { await api(`/occurrences/${found!.source}/intro/${url.split('/').pop()}`, { method: 'DELETE' }); load(); }
    catch (e) { say(e instanceof ApiError ? e.message : t('state.error')); }
  };

  const record = async (kind: 'video' | 'voice') => {
    const type = pick(kind === 'video' ? ['video/mp4', 'video/webm'] : ['audio/mp4', 'audio/webm']);
    if (!type || !navigator.mediaDevices?.getUserMedia) { say(t('intro.noRecorder')); return; }
    let stream: MediaStream;
    try { stream = await navigator.mediaDevices.getUserMedia(kind === 'video' ? { audio: true, video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 800 } } } : { audio: true }); }
    catch { say(t('intro.noAccess')); return; }
    const chunks: Blob[] = [];
    const r = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 800_000, audioBitsPerSecond: 48_000 });
    let left = SECONDS[kind];
    const tick = setInterval(() => { left -= 1; setRec({ kind, left }); if (left <= 0 && r.state !== 'inactive') r.stop(); }, 1000);
    const release = () => { clearInterval(tick); stream.getTracks().forEach((x) => x.stop()); };
    r.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    r.onstop = () => { release(); setRec(null); void upload(kind, [new File(chunks, `${kind}.${type.includes('mp4') ? 'mp4' : 'webm'}`, { type })]); };
    stopper.current = () => { r.onstop = null; if (r.state !== 'inactive') r.stop(); release(); };
    finish.current = () => { if (r.state !== 'inactive') r.stop(); };
    setRec({ kind, left }); r.start(1000);
    if (kind === 'video') requestAnimationFrame(() => { if (live.current) { live.current.srcObject = stream; void live.current.play(); } });
  };

  if (!found) return null;
  const edit = found.can_edit && !ended;
  if (!edit && !found.video && !found.voice && !found.photos.length) return null;

  const choose = (kind: 'photo' | 'video' | 'voice', accept: string, label: string, multiple = false) => (
    <label className="chip chip--sm intro__pick">
      {label}
      <input type="file" accept={accept} multiple={multiple} disabled={busy} onChange={(e) => { const f = [...(e.target.files ?? [])]; e.target.value = ''; if (f.length) void upload(kind, f); }} />
    </label>
  );
  const drop = (url: string) => edit && found.source === eventId && <button type="button" className="link intro__rm" onClick={() => void remove(url)}>{t('evt.manage.remove')}</button>;

  return (
    <section className="intro" aria-label={t('intro.title')}>
      <span className="label">{t('intro.title')}</span>
      {found.video && <div className="intro__video"><Reel src={found.video} />{drop(found.video)}</div>}
      {found.voice && (
        <div className="intro__voice">
          <span className="caption">{t('intro.voice')}</span>
          <audio controls preload="metadata" src={resolveMediaUrl(found.voice) ?? ''} />
          {drop(found.voice)}
        </div>
      )}
      {found.photos.length > 0 && (
        <div className="intro__gallery">
          {found.photos.map((u) => (
            <figure key={u}>
              <button type="button" onClick={() => setBig(u)} aria-label={t('intro.openPhoto')}><img src={resolveMediaUrl(u) ?? ''} alt="" loading="lazy" /></button>
              {drop(u)}
            </figure>
          ))}
        </div>
      )}
      {edit && !rec && (
        <div className="intro__add">
          <p className="caption">{t('intro.hint')}</p>
          <div className="chips">
            {choose('photo', 'image/*', t('intro.addPhotos'), true)}
            <button type="button" className="chip chip--sm" disabled={busy} onClick={() => void record('video')}>{t('intro.recordVideo')}</button>
            {choose('video', 'video/mp4,video/webm,video/quicktime', t('intro.pickVideo'))}
            <button type="button" className="chip chip--sm" disabled={busy} onClick={() => void record('voice')}>{t('intro.recordVoice')}</button>
            {choose('voice', 'audio/*', t('intro.pickVoice'))}
          </div>
          {busy && <span className="caption" role="status">{t('state.loading')}</span>}
        </div>
      )}
      {rec && (
        <div className="intro__rec" role="status">
          {rec.kind === 'video' && <video ref={live} muted playsInline />}
          <b>{t('intro.recording', { count: rec.left })}</b>
          <button type="button" className="btn btn--primary" onClick={() => finish.current()}>{t('intro.stop')}</button>
        </div>
      )}
      {big && <button type="button" className="intro__big" onClick={() => setBig(null)} aria-label={t('common.back')}><img src={resolveMediaUrl(big) ?? ''} alt="" /></button>}
    </section>
  );
}
