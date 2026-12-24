import json
import threading
import time

import pika
import pytest
from flask import Flask, jsonify
from linkpulse_common import click_queue
from linkpulse_common.testing import use_test_cache, use_test_queue
from werkzeug.serving import make_server


class FakeLinks:
    """Al posto di links-service: un piccolo server HTTP con le risposte decise dal test."""

    def __init__(self):
        self.links = {}
        self.status = 200
        self.calls = 0
        app = Flask("fake-links")

        @app.get("/internal/links/<slug>")
        def resolve(slug):
            self.calls += 1
            if self.status != 200:
                return jsonify(error="errore"), self.status
            if slug not in self.links:
                return jsonify(error="Link non trovato"), 404
            return jsonify(self.links[slug])

        self.server = make_server("127.0.0.1", 0, app, threaded=True)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def add(self, slug, url="https://example.com/", expires_at=None):
        self.links[slug] = {"id": 1, "user_id": 7, "url": url, "expires_at": expires_at}


class Clicks:
    """Legge gli eventi arrivati nella coda di test."""

    def __init__(self):
        self.channel = pika.Connection(click_queue.connection_parameters()).channel()
        click_queue.declare(self.channel)

    def next(self, timeout=5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            method, properties, body = self.channel.basic_get(click_queue.queue_name(), auto_ack=True)
            if method:
                return json.loads(body), properties
            time.sleep(0.02)
        return None, None

    def clear(self, publisher):
        """Aspetta gli eventi del test precedente, ancora in viaggio, e li scarta."""
        publisher.publish({"id": "ultimo"})
        while (event := self.next()[0])["id"] != "ultimo":
            pass


@pytest.fixture(scope="session")
def fake_links():
    return FakeLinks()


@pytest.fixture(scope="session")
def app(fake_links):
    use_test_cache("redirect")
    use_test_queue("redirect")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("LINKS_SERVICE_URL", fake_links.url)
        from app import create_app

        app = create_app()
    yield app
    app.extensions["publisher"].stop()


@pytest.fixture(scope="session")
def queue(app):
    return Clicks()


@pytest.fixture
def client(app, fake_links, queue):
    app.extensions["redis"].flushdb()
    queue.clear(app.extensions["publisher"])
    fake_links.links.clear()
    fake_links.status, fake_links.calls = 200, 0
    return app.test_client()
