"""Formato del nome di un link breve."""

import re

SLUG_RE = re.compile(r"[A-Za-z0-9_-]{3,50}")
