import pytest
from linkpulse_common import db, tokens
from linkpulse_common.testing import use_test_cache, use_test_database


@pytest.fixture(scope="session")
def app():
    use_test_database()
    use_test_cache("links")
    from app import create_app

    app = create_app()
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    yield app
    app.extensions["db_pool"].close()


@pytest.fixture
def client(app):
    with app.app_context(), db.connection() as conn:
        conn.execute("TRUNCATE links.links RESTART IDENTITY")
    app.extensions["redis"].flushdb()
    return app.test_client()


@pytest.fixture
def user(app):
    """Header di autenticazione per l'utente con l'id indicato."""

    def headers(user_id=1):
        with app.app_context():
            return {"Authorization": f"Bearer {tokens.create_token(user_id)}"}

    return headers
