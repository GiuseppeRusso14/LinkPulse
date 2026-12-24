"""Lettura degli eventi di click da RabbitMQ."""

import threading

import pika
import psycopg
from linkpulse_common import click_queue
from pika.exceptions import AMQPError

from . import clicks, events

CONNECT_TIMEOUT = 5
RETRY_SECONDS = 2
# Messaggi ricevuti in anticipo, in attesa di essere elaborati.
PREFETCH = 50


class ClickConsumer:
    def __init__(self, app, stopping):
        self._app = app
        self._logger = app.logger
        self._stopping = stopping

    def run(self):
        """Legge la coda finché non viene chiesto di fermarsi, riconnettendosi se serve."""
        while not self._stopping.is_set():
            try:
                self._consume()
            except Exception as error:
                self._logger.warning("RabbitMQ non raggiungibile, nuovo tentativo: %r", error)
                self._stopping.wait(RETRY_SECONDS)

    def _consume(self):
        cancelled = threading.Event()
        connection = pika.Connection(click_queue.connection_parameters(), timeout=CONNECT_TIMEOUT)
        try:
            channel = connection.channel()
            click_queue.declare(channel)
            channel.basic_qos(prefetch_count=PREFETCH)
            channel.add_on_cancel_callback(lambda *_: cancelled.set())
            channel.basic_consume(click_queue.queue_name(), self._on_message)
            self._logger.info("In ascolto sulla coda %s", click_queue.queue_name())
            while not self._stopping.wait(0.5):
                if cancelled.is_set() or not channel.is_open:
                    raise ConnectionError("connessione interrotta")
        finally:
            connection.abort(timeout=CONNECT_TIMEOUT)

    def _on_message(self, channel, method, properties, body):
        try:
            self._process(channel, method.delivery_tag, body)
        except AMQPError as error:
            # Connessione persa prima della conferma: RabbitMQ consegnerà di nuovo il
            # messaggio e il salvataggio, già avvenuto, non verrà ripetuto.
            self._logger.warning("Conferma non inviata: %r", error)

    def _process(self, channel, tag, body):
        try:
            click = events.parse(body)
        except events.InvalidEvent as error:
            self._reject(channel, tag, error)
            return

        # In chiusura si esce senza conferma: il messaggio torna in coda.
        while not self._stopping.is_set():
            try:
                with self._app.app_context():
                    clicks.save(click)
            except psycopg.DataError as error:
                self._reject(channel, tag, error)
                return
            except psycopg.Error as error:
                # Il problema è del database, non del messaggio: si aspetta e si riprova.
                self._logger.warning("Click non salvato, nuovo tentativo: %s", error)
                self._stopping.wait(RETRY_SECONDS)
                continue
            # La conferma parte solo dopo il commit: prima, un guasto farebbe perdere il click.
            channel.basic_ack(tag)
            return

    def _reject(self, channel, tag, error):
        """Scarta un messaggio non valido, che finisce nella coda clicks.dead."""
        self._logger.error("Messaggio non valido: %s", error)
        channel.basic_reject(tag, requeue=False)
