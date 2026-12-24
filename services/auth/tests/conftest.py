import pytest
from linkpulse_common import db
from linkpulse_common.testing import use_test_database


@pytest.fixture(scope="session")
def app():
    use_test_database()
    from app import create_app

    app = create_app()
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    yield app
    app.extensions["db_pool"].close()


@pytest.fixture
def client(app):
    with app.app_context(), db.connection() as conn:
        conn.execute("TRUNCATE auth.users RESTART IDENTITY")
    return app.test_client()
