"""A time zone name typed by a client is checked before it is stored: an unknown one would
otherwise break every screen that works out this person's times."""

from __future__ import annotations

from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import AfterValidator


def _known(name: str) -> str:
    try:
        ZoneInfo(name)
    except Exception:
        raise ValueError("unknown time zone") from None
    return name


TimeZone = Annotated[str, AfterValidator(_known)]
