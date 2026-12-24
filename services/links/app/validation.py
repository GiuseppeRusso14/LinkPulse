"""Controllo dei dati ricevuti e generazione degli slug."""

import re
import secrets
import string
from datetime import datetime, timezone
from urllib.parse import urlsplit

from flask import current_app
from linkpulse_common.errors import ApiError

SLUG_RE = re.compile(r"[A-Za-z0-9_-]{3,50}")
SLUG_ALPHABET = string.ascii_letters + string.digits
SLUG_LENGTH = 7
MAX_URL = 2048


def random_slug():
    return "".join(secrets.choice(SLUG_ALPHABET) for _ in range(SLUG_LENGTH))


def check_slug(value):
    if not isinstance(value, str) or not SLUG_RE.fullmatch(value):
        raise ApiError(
            400, "Il nome del link può contenere da 3 a 50 caratteri: lettere, cifre, trattini"
        )
    return value


def check_url(value):
    invalid = ApiError(400, "Inserire un indirizzo valido che inizi con http:// o https://")
    if not isinstance(value, str):
        raise invalid
    url = value.strip()
    if len(url) > MAX_URL:
        raise ApiError(400, f"L'indirizzo può avere al massimo {MAX_URL} caratteri")
    if re.search(r"[\s\x00-\x1f\x7f]", url):
        raise invalid
    try:
        parts = urlsplit(url)
        host, _ = parts.hostname, parts.port  # port solleva ValueError se non è valida
    except ValueError:
        raise invalid from None
    # Solo http e https: "javascript:" e simili sarebbero pericolosi per chi apre il link.
    if parts.scheme not in ("http", "https") or not host:
        raise invalid

    base = urlsplit(current_app.config["PUBLIC_BASE_URL"])
    if parts.netloc.lower() == base.netloc.lower() and parts.path.startswith("/r/"):
        raise ApiError(400, "L'indirizzo è già un link breve di LinkPulse")
    return url


def check_expiry(value):
    """Data in formato ISO 8601 con fuso orario, oppure None per nessuna scadenza."""
    if value is None:
        return None
    invalid = ApiError(400, "La scadenza deve essere una data ISO 8601 con fuso orario")
    if not isinstance(value, str):
        raise invalid
    try:
        expires_at = datetime.fromisoformat(value)
        if expires_at.tzinfo is None:
            raise invalid
        expires_at = expires_at.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise invalid from None
    if expires_at <= datetime.now(timezone.utc):
        raise ApiError(400, "La scadenza deve essere una data futura")
    return expires_at
