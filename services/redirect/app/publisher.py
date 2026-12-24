"""Pubblicazione degli eventi di click su RabbitMQ.

Gli eventi passano da una coda in memoria a un thread separato, che è l'unico a
parlare con RabbitMQ. Il redirect quindi non aspetta mai il broker, nemmeno
quando è lento o fermo: in quel caso gli eventi restano in memoria finché
la connessione non torna.
"""

import atexit
import json
import queue
import threading
import time

import pika
from linkpulse_common import click_queue

MAX_PENDING = 10_000
CONNECT_TIMEOUT = 5
CONFIRM_TIMEOUT = 5
RETRY_SECONDS = 2
STOP_TIMEOUT = 5


class ClickPublisher:
    def __init__(self, logger):
        self._logger = logger
        self._params = click_queue.connection_parameters()
        self._events = queue.Queue(maxsize=MAX_PENDING)
        self._stopping = threading.Event()
        self._connection = None
        self._channel = None
        self._confirms = None
        self._thread = threading.Thread(target=self._run, name="click-publisher", daemon=True)
        self._thread.start()
        # Alla chiusura del servizio si inviano gli eventi ancora in memoria.
        atexit.register(self.stop)

    def publish(self, event):
        """Accoda l'evento e ritorna subito."""
        try:
            self._events.put_nowait(event)
        except queue.Full:
            self._logger.error("Troppi eventi in attesa: click %s scartato", event["id"])

    def stop(self, timeout=STOP_TIMEOUT):
        self._stopping.set()
        self._thread.join(timeout)
        if self._thread.is_alive() or not self._events.empty():
            self._logger.error("Chiusura con eventi di click non inviati")

    def _run(self):
        while True:
            try:
                event = self._events.get(timeout=0.5)
            except queue.Empty:
                if self._stopping.is_set():
                    break
                continue
            self._send_until_done(event)
        self._disconnect()

    def _send_until_done(self, event):
        while True:
            try:
                self._send(event)
                return
            except Exception as error:
                # Qualunque sia l'errore il thread deve continuare: se si fermasse,
                # tutti i click successivi andrebbero persi.
                self._logger.warning("RabbitMQ non raggiungibile, nuovo tentativo: %r", error)
                self._disconnect()
                time.sleep(RETRY_SECONDS)

    def _send(self, event):
        if self._channel is None or not self._channel.is_open:
            self._connect()
        self._channel.basic_publish(
            exchange=click_queue.exchange_name(),
            routing_key="",
            body=json.dumps(event).encode(),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
                message_id=event["id"],
            ),
        )
        # L'evento è al sicuro solo quando RabbitMQ conferma di averlo preso in carico.
        try:
            confirmed = self._confirms.get(timeout=CONFIRM_TIMEOUT)
        except queue.Empty:
            confirmed = False
        if not confirmed:
            raise ConnectionError("evento non confermato")

    def _connect(self):
        self._disconnect()
        # Una coda nuova a ogni connessione: le conferme di quella vecchia non contano più.
        confirms = self._confirms = queue.SimpleQueue()
        self._connection = pika.Connection(
            self._params,
            on_close_callback=lambda *_: confirms.put(False),
            timeout=CONNECT_TIMEOUT,
        )
        channel = self._connection.channel()
        click_queue.declare(channel)
        channel.confirm_delivery(
            lambda frame: confirms.put(isinstance(frame.method, pika.spec.Basic.Ack))
        )
        self._channel = channel

    def _disconnect(self):
        connection, self._connection, self._channel = self._connection, None, None
        if connection is not None:
            connection.abort(timeout=2)
