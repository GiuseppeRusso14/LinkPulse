"""links-service: creazione, modifica ed eliminazione dei link brevi."""

from flask import Flask
from linkpulse_common import config, db, errors, health, link_cache, tokens

from .internal import bp as internal_bp
from .routes import bp


def create_app():
    app = Flask(__name__)
    app.config["PUBLIC_BASE_URL"] = config.required("PUBLIC_BASE_URL").rstrip("/")
    errors.init_app(app)
    tokens.init_app(app)
    db.init_app(app, "schema.sql")
    link_cache.init_app(app)
    # Redis non è tra i controlli: senza cache il servizio funziona comunque.
    health.init_app(app, {"database": db.ping})
    app.register_blueprint(bp)
    app.register_blueprint(internal_bp)
    return app
