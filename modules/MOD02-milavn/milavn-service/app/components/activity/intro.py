"""What a host adds to introduce a class or event: a few photos, a voice note and one short video (owner, 25 Dec 2026).

The files are the record: `class-media/<occurrence_id>/<kind>-<random>.<ext>` under the media root, so no table is
needed. They are private (app/api/routes/media.py) and answered only to people who can see the plan. Each file is at
most 4 MB, because the hosting refuses a larger upload.
"""

from __future__ import annotations

import shutil
from uuid import UUID, uuid4

from app import media_files
from app.config.settings import get_settings

FOLDER = "class-media"
MAX_PHOTOS = 6
MAX_BYTES = 4 * media_files.MB
KINDS = ("photo", "voice", "video")


class NotAccepted(Exception):
    pass


class TooMany(Exception):
    pass


def _dir(occurrence_id: UUID):  # noqa: ANN202
    return get_settings().media_root / FOLDER / str(occurrence_id)


def listing(occurrence_id: UUID) -> dict:
    """{'photos': [urls], 'voice': url|None, 'video': url|None}, oldest photo first."""
    found: dict = {"photos": [], "voice": None, "video": None}
    d = _dir(occurrence_id)
    if not d.is_dir():
        return found
    for f in sorted(d.iterdir(), key=lambda p: p.name):
        url = f"/media/{FOLDER}/{occurrence_id}/{f.name}"
        kind = f.name.split("-", 1)[0]
        if kind == "photo":
            found["photos"].append(url)
        elif kind in ("voice", "video"):
            found[kind] = url
    return found


def is_empty(found: dict) -> bool:
    return not (found["photos"] or found["voice"] or found["video"])


def sniff(kind: str, upload) -> str:  # noqa: ANN001
    """The extension for the file's real type, from its first bytes; the label is never trusted."""
    if kind == "photo":
        try:
            return media_files.sniff_image(upload)
        except media_files.NotAnImage as exc:
            raise NotAccepted from exc
    head = upload.file.read(12)
    upload.file.seek(0)
    mp4 = head[4:8] == b"ftyp"
    webm = head[:4] == b"\x1a\x45\xdf\xa3"
    if kind == "video" and (mp4 or webm):
        return ".mp4" if mp4 else ".webm"
    if kind == "voice":
        if mp4:
            return ".m4a"
        if webm:
            return ".weba"
        if head[:4] == b"OggS":
            return ".ogg"
        if head[:3] == b"ID3" or head[:2] in (b"\xff\xfb", b"\xff\xf3"):
            return ".mp3"
    raise NotAccepted


def add(occurrence_id: UUID, kind: str, upload) -> str:  # noqa: ANN001
    if kind not in KINDS:
        raise NotAccepted
    ext = sniff(kind, upload)
    media_files.check_size(upload, MAX_BYTES)
    before = listing(occurrence_id)
    if kind == "photo" and len(before["photos"]) >= MAX_PHOTOS:
        raise TooMany
    # Names start with the time so photos keep the order they were added.
    from time import time

    name = f"{kind}-{int(time() * 1000):x}{uuid4().hex[:6]}{ext}"
    media_files.store(upload, f"{FOLDER}/{occurrence_id}", kind, ext, MAX_BYTES, name=name)
    if kind != "photo" and before[kind]:  # one voice note and one video: the new one replaces the old
        remove(occurrence_id, before[kind].rsplit("/", 1)[-1])
    return name


def remove(occurrence_id: UUID, name: str) -> None:
    media_files.remove(f"{FOLDER}/{occurrence_id}/{name}")


def remove_all(occurrence_id: UUID) -> None:
    shutil.rmtree(_dir(occurrence_id), ignore_errors=True)
