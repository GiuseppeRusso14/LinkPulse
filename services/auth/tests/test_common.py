import pytest
from linkpulse_common import config, health, tokens
from flask import Flask


def test_health_endpoints(client):
    assert client.get("/healthz").status_code == 200
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json["checks"] == {"database": "ok"}


def test_not_ready_when_a_dependency_is_down():
    def broken():
        raise ConnectionError

    app = Flask(__name__)
    health.init_app(app, {"database": broken})
    client = app.test_client()
    assert client.get("/readyz").status_code == 503
    assert client.get("/healthz").status_code == 200


def test_init_db_can_be_repeated(app):
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0


@pytest.mark.parametrize("secret", ["", "troppo-corta"])
def test_service_does_not_start_with_a_weak_secret(monkeypatch, secret):
    monkeypatch.setenv("JWT_SECRET", secret)
    with pytest.raises(config.ConfigError):
        tokens.init_app(Flask(__name__))


def test_integer_setting_must_be_a_number(monkeypatch):
    monkeypatch.setenv("DB_PORT", "abc")
    with pytest.raises(config.ConfigError):
        config.integer("DB_PORT", 5432)
