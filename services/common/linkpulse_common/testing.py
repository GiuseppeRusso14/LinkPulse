"""Supporto ai test: un database separato, così i dati di sviluppo non vengono toccati."""

import os

import psycopg
from psycopg import sql

TEST_DB = "linkpulse_test"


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
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB,)).fetchone()
        if not exists:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(TEST_DB)))
    os.environ["DB_NAME"] = TEST_DB
