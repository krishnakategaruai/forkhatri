"""Vercel entry point: the mangaly API. See common.py."""

from deploy.vercel.common import create

app = create("mangaly")
