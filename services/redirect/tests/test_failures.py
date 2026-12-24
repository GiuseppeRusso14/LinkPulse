"""Il redirect deve funzionare anche quando le altre parti del sistema sono ferme."""

import logging
import time

import pytest
from app.publisher import ClickPublisher
from linkpulse_common import link_cache


@pytest.mark.parametrize("status", [500, 503])
def test_links_service_errors_are_not_cached(client, fake_links, status):
    fake_links.add("prova")
    fake_links.status = status
    assert client.get("/r/prova").status_code == 503
    fake_links.status = 200
    assert client.get("/r/prova").status_code == 302


def test_cached_links_work_without_links_service(app, client, fake_links, monkeypatch):
    fake_links.add("prova")
    client.get("/r/prova")
    monkeypatch.setitem(app.config, "LINKS_SERVICE_URL", "http://127.0.0.1:1")
    assert client.get("/r/prova").status_code == 302
    assert client.get("/r/altro-link").status_code == 503


def test_redirect_works_without_redis(app, client, fake_links, monkeypatch):
    fake_links.add("prova")
    monkeypatch.setitem(app.extensions, "redis", link_cache.connect("redis://127.0.0.1:1/0"))
    assert client.get("/r/prova").status_code == 302


def test_events_wait_in_memory_until_rabbitmq_is_back(app, queue, client, monkeypatch):
    monkeypatch.setattr("app.publisher.RETRY_SECONDS", 0.05)
    publisher = ClickPublisher(logging.getLogger("test"))
    send = publisher._send
    broken = True

    def unstable_send(event):
        if broken:
            raise ConnectionRefusedError
        send(event)

    monkeypatch.setattr(publisher, "_send", unstable_send)
    start = time.monotonic()
    for n in range(3):
        publisher.publish({"id": str(n)})
    assert time.monotonic() - start < 0.05  # chi pubblica non aspetta
    assert queue.next(timeout=0.3) == (None, None)

    broken = False
    assert [queue.next()[0]["id"] for _ in range(3)] == ["0", "1", "2"]
    publisher.stop()


def test_pending_events_are_sent_before_closing(app, queue, client):
    publisher = ClickPublisher(logging.getLogger("test"))
    for n in range(50):
        publisher.publish({"id": str(n)})
    publisher.stop()
    assert [queue.next()[0]["id"] for _ in range(50)] == [str(n) for n in range(50)]


def test_events_are_dropped_when_memory_is_full(app, caplog, monkeypatch):
    monkeypatch.setattr("app.publisher.MAX_PENDING", 1)
    monkeypatch.setattr(ClickPublisher, "_run", lambda self: None)
    publisher = ClickPublisher(logging.getLogger("test"))
    publisher.publish({"id": "primo"})
    publisher.publish({"id": "secondo"})
    assert "secondo scartato" in caplog.text
