"""Risposte di errore in JSON, uguali per tutti i servizi."""

import json

import psycopg
from flask import jsonify, request
from werkzeug.exceptions import HTTPException


# Dimensione massima del corpo di una richiesta.
MAX_BODY_BYTES = 64 * 1024


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def json_body():
    """Corpo della richiesta, che deve essere un oggetto JSON."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "Il corpo della richiesta deve essere un oggetto JSON")
    try:
        # JSON ammette sequenze come "\ud800", che non sono testo valido in UTF-8.
        json.dumps(data, ensure_ascii=False).encode()
    except UnicodeEncodeError:
        raise ApiError(400, "La richiesta contiene caratteri non validi") from None
    return data


def init_app(app):
    app.config["MAX_CONTENT_LENGTH"] = MAX_BODY_BYTES

    @app.errorhandler(ApiError)
    def api_error(error):
        return jsonify(error=error.message), error.status

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.name), error.code

    @app.errorhandler(psycopg.OperationalError)
    def database_error(error):
        app.logger.error("Database non disponibile: %s", error)
        return jsonify(error="Servizio momentaneamente non disponibile"), 503
