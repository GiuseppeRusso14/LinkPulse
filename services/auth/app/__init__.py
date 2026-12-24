"""auth-service: registrazione e login degli utenti, rilascio del token JWT."""

from flask import Flask
from linkpulse_common import db, errors, health, tokens

from .routes import bp


def create_app():
    app = Flask(__name__)
    errors.init_app(app)
    tokens.init_app(app)
    db.init_app(app, "schema.sql")
    health.init_app(app, {"database": db.ping})
    app.register_blueprint(bp)
    return app
