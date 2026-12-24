"""Il worker con RabbitMQ e PostgreSQL veri."""

import json
import threading
import time

import pika
import psycopg
import pytest
from app import clicks
from app.consumer import ClickConsumer
from linkpulse_common import click_queue, db


class Broker:
    def __init__(self):
        self.channel = pika.Connection(click_queue.connection_parameters()).channel()
        click_queue.declare(self.channel)

    def purge(self):
        for name in (click_queue.queue_name(), click_queue.dead_queue_name()):
            self.channel.queue_purge(name)

    def publish(self, *messages):
        for message in messages:
            body = message if isinstance(message, bytes) else json.dumps(message).encode()
            self.channel.basic_publish(click_queue.exchange_name(), "", body)

    def waiting(self, name):
        return self.channel.queue_declare(name, passive=True, durable=True).method.message_count


def wait_until(condition, timeout=8):
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "condizione non raggiunta in tempo"
        time.sleep(0.02)


@pytest.fixture(scope="session")
def broker(app):
    return Broker()


@pytest.fixture
def worker(app, client, broker, monkeypatch):
    """Avvia e ferma il worker in un thread."""
    monkeypatch.setattr("app.consumer.RETRY_SECONDS", 0.05)
    broker.purge()
    running = []

    def start():
        stopping = threading.Event()
        thread = threading.Thread(target=ClickConsumer(app, stopping).run)
        thread.start()

        def stop():
            stopping.set()
            thread.join(10)
            assert not thread.is_alive()

        running.append(stop)
        return stop

    yield start
    for stop in running:
        stop()


@pytest.fixture
def saved(app):
    def count():
        with app.app_context(), db.connection() as conn:
            return conn.execute("SELECT count(*) AS n FROM analytics.clicks").fetchone()["n"]

    return count


def test_clicks_are_saved_and_acknowledged(broker, worker, saved, event):
    broker.publish(*[event() for _ in range(120)])
    stop = worker()
    wait_until(lambda: saved() == 120)
    stop()
    assert broker.waiting(click_queue.queue_name()) == 0


def test_duplicate_messages_are_counted_once(broker, worker, saved, event):
    same = event()
    broker.publish(same, same, event())
    stop = worker()
    wait_until(lambda: saved() == 2)
    stop()
    assert broker.waiting(click_queue.queue_name()) == 0


def test_invalid_messages_go_to_the_dead_letter_queue(broker, worker, saved, event):
    too_big = event(link_id=2**70)  # formalmente valido, ma il database lo rifiuta
    broker.publish(b"non json", too_big, event())
    worker()
    wait_until(lambda: saved() == 1)
    wait_until(lambda: broker.waiting(click_queue.dead_queue_name()) == 2)


def test_click_is_retried_while_the_database_is_down(broker, worker, saved, event, monkeypatch):
    save, failures = clicks.save, iter([psycopg.OperationalError("database fermo")] * 3)

    def unstable_save(click):
        error = next(failures, None)
        if error:
            raise error
        return save(click)

    monkeypatch.setattr("app.clicks.save", unstable_save)
    broker.publish(event())
    worker()
    wait_until(lambda: saved() == 1)
    assert broker.waiting(click_queue.dead_queue_name()) == 0


def test_unsaved_clicks_return_to_the_queue_on_shutdown(broker, worker, saved, event, monkeypatch):
    attempted = threading.Event()

    def failing_save(click):
        attempted.set()
        raise psycopg.OperationalError("database fermo")

    with monkeypatch.context() as patch:
        patch.setattr("app.clicks.save", failing_save)
        broker.publish(*[event() for _ in range(5)])
        stop = worker()
        assert attempted.wait(5)
        stop()
    wait_until(lambda: broker.waiting(click_queue.queue_name()) == 5)

    worker()
    wait_until(lambda: saved() == 5)


def test_two_workers_share_the_queue(broker, worker, saved, event):
    broker.publish(*[event() for _ in range(200)])
    worker()
    worker()
    wait_until(lambda: saved() == 200)
