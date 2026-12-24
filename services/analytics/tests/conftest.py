import uuid
from datetime import datetime, timezone

import pytest
from linkpulse_common import db, tokens
from linkpulse_common.testing import use_test_database, use_test_queue


@pytest.fixture(scope="session")
def app():
    use_test_database()
    use_test_queue("analytics")
    from app import create_app

    app = create_app()
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    yield app
    app.extensions["db_pool"].close()


@pytest.fixture
def client(app):
    with app.app_context(), db.connection() as conn:
        conn.execute("TRUNCATE analytics.clicks")
    return app.test_client()


@pytest.fixture
def user(app):
    """Header di autenticazione per l'utente con l'id indicato."""

    def headers(user_id=7):
        with app.app_context():
            return {"Authorization": f"Bearer {tokens.create_token(user_id)}"}

    return headers


@pytest.fixture
def event():
    """Evento come quello pubblicato da redirect-service."""

    def build(**changes):
        return {
            "id": str(uuid.uuid4()),
            "link_id": 1,
            "user_id": 7,
            "clicked_at": datetime.now(timezone.utc).isoformat(),
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0 Safari/537.36",
            "referrer": "",
        } | changes

    return build
