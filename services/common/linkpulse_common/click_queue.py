"""Coda RabbitMQ degli eventi di click, condivisa tra redirect-service e analytics-service."""

import pika

from . import config


def connection_parameters():
    """Parametri di connessione; con amqps:// (Amazon MQ) la connessione è cifrata."""
    params = pika.URLParameters(config.required("RABBITMQ_URL"))
    params.socket_timeout = 3
    params.stack_timeout = 5
    params.blocked_connection_timeout = 5
    params.connection_attempts = 1
    params.heartbeat = 30
    return params


def exchange_name():
    return config.optional("CLICKS_NAME", "clicks")


def queue_name():
    return f"{exchange_name()}.analytics"


def dead_queue_name():
    return f"{exchange_name()}.dead"


def declare(channel):
    """Crea exchange e code, se non esistono.

    Lo fanno sia chi pubblica sia chi legge: così l'ordine di avvio dei servizi
    non conta e nessun evento va perso perché la coda non c'è ancora.
    """
    channel.exchange_declare(exchange_name(), exchange_type="fanout", durable=True)
    # Qui finiscono i messaggi che analytics-service rifiuta perché non validi.
    channel.queue_declare(dead_queue_name(), durable=True)
    channel.queue_declare(
        queue_name(),
        durable=True,
        arguments={
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": dead_queue_name(),
        },
    )
    channel.queue_bind(queue_name(), exchange_name())
