"""redirect-service: apre i link brevi e segnala i click."""

from flask import Flask
from linkpulse_common import config, errors, health, link_cache

from .publisher import ClickPublisher
from .routes import bp


def create_app():
    app = Flask(__name__)
    app.config["LINKS_SERVICE_URL"] = config.required("LINKS_SERVICE_URL").rstrip("/")
    errors.init_app(app)
    link_cache.init_app(app)
    # Nessuna dipendenza tra i controlli: con Redis o RabbitMQ fermi i redirect
    # funzionano ancora, e con links-service fermo funzionano quelli in cache.
    health.init_app(app, {})
    app.extensions["publisher"] = ClickPublisher(app.logger)
    app.register_blueprint(bp)
    return app
