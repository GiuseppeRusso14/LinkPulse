"""Processo che legge i click dalla coda: python -m app.worker"""

import logging
import signal
import threading

from flask import Flask
from linkpulse_common import db

from .consumer import ClickConsumer


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("pika").setLevel(logging.ERROR)

    # Serve solo l'accesso al database: niente API e niente chiave dei token.
    app = Flask("analytics-worker")
    db.init_app(app, "schema.sql")

    stopping = threading.Event()
    for name in (signal.SIGTERM, signal.SIGINT):
        signal.signal(name, lambda *_: stopping.set())
    ClickConsumer(app, stopping).run()
    app.extensions["db_pool"].close()
    app.logger.info("Worker terminato")


if __name__ == "__main__":
    main()
