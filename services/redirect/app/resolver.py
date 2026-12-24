"""Dal nome del link all'indirizzo originale, con la strategia cache-aside."""

import requests
from flask import current_app
from linkpulse_common import link_cache
from linkpulse_common.slugs import SLUG_RE

# Secondi di attesa per la connessione e per la risposta di links-service.
TIMEOUT = (1, 2)


class LinksUnavailable(Exception):
    """links-service non risponde e l'indirizzo non è in cache."""


def resolve(slug):
    """Restituisce i dati del link, oppure None se non esiste."""
    # Un nome in un formato non valido non può esistere: non serve cercarlo.
    if not SLUG_RE.fullmatch(slug):
        return None
    link = link_cache.get(slug)
    if link is link_cache.MISS:
        link = ask_links_service(slug)
        # Si salva anche "non esiste": chi prova nomi a caso non arriva ogni volta al database.
        link_cache.store_if_absent(slug, link)
    return link


def ask_links_service(slug):
    url = f"{current_app.config['LINKS_SERVICE_URL']}/internal/links/{slug}"
    try:
        response = requests.get(url, timeout=TIMEOUT)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        raise LinksUnavailable(str(error)) from error
