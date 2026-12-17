"""Vercel entry point: the milavn API. See common.py."""

from deploy.vercel.common import create

app = create("milavn")
