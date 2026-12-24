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

# Per quanto tempo si ricorda che un link è stato eliminato.
DELETED_TTL = 60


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


def _set(slug, value, ttl):
    try:
        current_app.extensions["redis"].set(key(slug), json.dumps(value), ex=ttl)
    except redis.RedisError as error:
        current_app.logger.warning("Cache non aggiornata per %s: %s", slug, error)
