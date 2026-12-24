"""Dal messaggio ricevuto dalla coda ai dati da salvare."""

import json
import uuid
from datetime import datetime
from urllib.parse import urlsplit

from . import user_agent


class InvalidEvent(Exception):
    """Il messaggio non è un evento di click valido: ritentare non servirebbe."""


def referrer_site(referrer):
    """Solo il nome del sito: l'indirizzo completo può contenere dati personali."""
    try:
        host = urlsplit(referrer).hostname
    except ValueError:
        return None
    return host.removeprefix("www.")[:253] if host else None


def parse(body):
    try:
        event = json.loads(body)
        clicked_at = datetime.fromisoformat(event["clicked_at"])
        if clicked_at.tzinfo is None:
            raise ValueError("data senza fuso orario")
        device, browser = user_agent.parse(event["user_agent"])
        return {
            "id": uuid.UUID(event["id"]),
            "link_id": int(event["link_id"]),
            "user_id": int(event["user_id"]),
            "clicked_at": clicked_at,
            "device": device,
            "browser": browser,
            "referrer": referrer_site(event["referrer"]),
        }
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise InvalidEvent(repr(error)) from error
