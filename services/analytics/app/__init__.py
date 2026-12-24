"""analytics-service: salva i click ricevuti dalla coda e calcola le statistiche.

La stessa immagine viene avviata in due modi: l'API (gunicorn) e il worker che
legge la coda (python -m app.worker). Si possono così scalare separatamente.
"""

from flask import Flask
from linkpulse_common import config, db, errors, health, tokens

from .routes import bp


def create_app():
    app = Flask(__name__)
    # Fuso orario usato per decidere a quale giorno appartiene un click.
    app.config["STATS_TIMEZONE"] = config.optional("STATS_TIMEZONE", "Europe/Rome")
    errors.init_app(app)
    tokens.init_app(app)
    db.init_app(app, "schema.sql")
    health.init_app(app, {"database": db.ping})
    app.register_blueprint(bp)
    return app
