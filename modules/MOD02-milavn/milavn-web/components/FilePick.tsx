'use client';

/* A file chooser in the member's own language, with the chosen file's name (the browser's own reads "No file chosen"). */
import { Glyph } from '@/components/Icons';

export default function FilePick({ label, chosen, accept, onPick }: { label: string; chosen?: string | null; accept: string; onPick: (f: File | null) => void }) {
  return (
    <label className="filepick">
      <span aria-hidden="true"><Glyph e="🖼" /></span>
      <span style={{ minWidth: 0 }}><b>{chosen || label}</b></span>
      <input type="file" accept={accept} aria-label={label} onChange={(e) => onPick(e.target.files?.[0] ?? null)} />
    </label>
  );
}
