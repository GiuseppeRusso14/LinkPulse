"""Supporto ai test: un database separato, così i dati di sviluppo non vengono toccati."""

import os
from urllib.parse import urlsplit

import psycopg
from psycopg import errors, sql

TEST_DB = "linkpulse_test"
# Un database logico di Redis per servizio: i test di due servizi possono girare insieme.
TEST_REDIS_DBS = {"links": 14, "redirect": 15}


def use_test_database():
    """Crea il database di test, se manca, e lo imposta nella configurazione."""
    with psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ.get("DB_PORT", "5432"),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        dbname="postgres",
        autocommit=True,
    ) as conn:
        try:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TEST_DB)))
        except (errors.DuplicateDatabase, errors.UniqueViolation):
            pass  # esiste già, o lo sta creando in questo momento un altro servizio
    os.environ["DB_NAME"] = TEST_DB


def use_test_cache(service):
    """Usa un database logico di Redis riservato ai test di un servizio."""
    url = urlsplit(os.environ["REDIS_URL"])
    os.environ["REDIS_URL"] = url._replace(path=f"/{TEST_REDIS_DBS[service]}").geturl()


def use_test_queue(service):
    """Usa exchange e code riservati ai test di un servizio."""
    os.environ["CLICKS_NAME"] = f"clicks_test_{service}"
