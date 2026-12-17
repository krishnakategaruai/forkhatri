"""Vercel entry point: the counsel API. See common.py."""

from deploy.vercel.common import create

app = create("counsel")
