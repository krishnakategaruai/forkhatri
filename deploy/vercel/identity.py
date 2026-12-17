"""Vercel entry point: the identity API. See common.py."""

from deploy.vercel.common import create

app = create("identity")
