"""Cache degli indirizzi in Redis, condivisa tra links-service e redirect-service.

links-service scrive sempre lo stato più recente di un link; redirect-service
legge da qui e, se il link manca, lo chiede a links-service.

Redis è solo un acceleratore: se non risponde, i servizi continuano a funzionare.
"""

import json

import redis
from flask import current_app
from redis.backoff import NoBackoff
from redis.retry import Retry

from . import config

# Per quanto tempo si ricorda che un link è stato eliminato o non esiste.
DELETED_TTL = 60

# Valore restituito da get() quando la cache non sa nulla del link.
MISS = object()


def connect(url):
    return redis.Redis.from_url(
        url,
        decode_responses=True,
        # Attese brevi e un solo nuovo tentativo: una cache lenta non deve
        # rallentare il servizio.
        socket_connect_timeout=0.5,
        socket_timeout=0.5,
        retry=Retry(NoBackoff(), 1),
    )


def init_app(app):
    app.extensions["redis"] = connect(config.required("REDIS_URL"))
    # Anche se un aggiornamento della cache va perso, il vecchio valore dura al massimo così.
    app.config["CACHE_TTL_SECONDS"] = config.integer("CACHE_TTL_SECONDS", 600)


def key(slug):
    return f"link:{slug}"


def store(slug, link):
    """Scrive lo stato attuale del link, sostituendo quello precedente."""
    _set(slug, link, current_app.config["CACHE_TTL_SECONDS"])


def mark_deleted(slug):
    """Segna il link come eliminato.

    Si scrive un valore nullo invece di cancellare la chiave: così una lettura
    iniziata prima dell'eliminazione non può rimettere in cache il vecchio indirizzo.
    """
    _set(slug, None, DELETED_TTL)


def get(slug):
    """Restituisce i dati del link, None se il link non esiste, oppure MISS."""
    try:
        value = current_app.extensions["redis"].get(key(slug))
    except redis.RedisError as error:
        current_app.logger.warning("Cache non leggibile per %s: %s", slug, error)
        return MISS
    return MISS if value is None else json.loads(value)


def store_if_absent(slug, link):
    """Salva ciò che ha risposto links-service (None se il link non esiste).

    Se nel frattempo links-service ha scritto un valore più recente, resta quello.
    """
    ttl = DELETED_TTL if link is None else current_app.config["CACHE_TTL_SECONDS"]
    _set(slug, link, ttl, only_if_absent=True)


def _set(slug, value, ttl, only_if_absent=False):
    try:
        current_app.extensions["redis"].set(
            key(slug), json.dumps(value), ex=ttl, nx=only_if_absent
        )
    except redis.RedisError as error:
        current_app.logger.warning("Cache non aggiornata per %s: %s", slug, error)
