"""Accesso a PostgreSQL tramite un pool di connessioni."""

import click
from flask import current_app
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from . import config

# Chiave arbitraria del lock usato durante la creazione delle tabelle.
INIT_LOCK_KEY = 7205


def init_app(app, schema_file):
    """Apre il pool e aggiunge al servizio il comando `flask init-db`."""
    pool = ConnectionPool(
        kwargs={
            "host": config.required("DB_HOST"),
            "port": config.integer("DB_PORT", 5432),
            "dbname": config.required("DB_NAME"),
            "user": config.required("DB_USER"),
            "password": config.required("DB_PASSWORD"),
            "sslmode": config.optional("DB_SSLMODE", "prefer"),
            "connect_timeout": 5,
            "row_factory": dict_row,
        },
        min_size=1,
        max_size=config.integer("DB_POOL_SIZE", 5),
        timeout=5,
        # Scarta le connessioni interrotte, per esempio dopo un riavvio del database.
        check=ConnectionPool.check_connection,
        # Il servizio parte anche se il database non è ancora pronto:
        # finché non lo è, /readyz risponde 503.
        open=True,
    )
    app.extensions["db_pool"] = pool

    @app.cli.command("init-db")
    def init_db():
        """Crea lo schema e le tabelle del servizio, se non esistono."""
        with app.open_resource(schema_file, "r", encoding="utf-8") as f:
            sql = f.read()
        with pool.connection() as conn:
            # Con più repliche che partono insieme, una sola alla volta crea le tabelle.
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (INIT_LOCK_KEY,))
            conn.execute(sql)
        click.echo("Schema del database pronto")


def connection(timeout=None):
    """Connessione dal pool: commit all'uscita dal blocco, rollback in caso di errore."""
    return current_app.extensions["db_pool"].connection(timeout)


def ping():
    # Attesa breve: la risposta deve arrivare entro il timeout della probe.
    with connection(timeout=1) as conn:
        conn.execute("SELECT 1")
