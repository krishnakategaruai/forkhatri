"""Vercel entry point: the vyapar API. See common.py."""

from deploy.vercel.common import create

app = create("vyapar")
