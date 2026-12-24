"""Lettura della configurazione dalle variabili d'ambiente.

Gli stessi container girano in locale e su AWS: cambiano solo le variabili
(ConfigMap e Secret di Kubernetes), non il codice.
"""

import os


class ConfigError(RuntimeError):
    """Configurazione mancante o non valida: il servizio non deve partire."""


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(f"Variabile d'ambiente obbligatoria mancante: {name}")
    return value


def optional(name, default):
    return os.environ.get(name, "").strip() or default


def integer(name, default):
    value = optional(name, str(default))
    try:
        return int(value)
    except ValueError:
        raise ConfigError(f"{name} deve essere un numero intero, trovato {value!r}") from None
