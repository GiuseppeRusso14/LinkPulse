import json
import time

import pytest
from linkpulse_common import link_cache

URL = "https://example.com/"


@pytest.fixture
def link(client, user):
    data = {"url": URL, "slug": "prova"}
    return client.post("/api/links", json=data, headers=user(7)).json["link"]


def cached(app, slug="prova"):
    return json.loads(app.extensions["redis"].get(link_cache.key(slug)))


def test_internal_endpoint_and_cache_have_the_same_data(app, client, link):
    response = client.get("/internal/links/prova")
    assert response.status_code == 200
    assert response.json == {"id": link["id"], "user_id": 7, "url": URL, "expires_at": None}
    assert cached(app) == response.json
    assert 0 < app.extensions["redis"].ttl(link_cache.key("prova")) <= 600


@pytest.mark.parametrize("slug", ["inesistente", "%00", "a", "%ff%fe"])
def test_internal_endpoint_with_unknown_slug(client, slug):
    assert client.get(f"/internal/links/{slug}").status_code == 404


def test_update_replaces_the_cached_address(app, client, user, link):
    new = "https://example.com/nuovo"
    client.patch(f"/api/links/{link['id']}", json={"url": new}, headers=user(7))
    assert cached(app)["url"] == new


def test_delete_is_remembered_and_the_slug_can_be_reused(app, client, user, link):
    client.delete(f"/api/links/{link['id']}", headers=user(7))
    assert cached(app) is None
    assert 0 < app.extensions["redis"].ttl(link_cache.key("prova")) <= 60

    client.post("/api/links", json={"url": URL, "slug": "prova"}, headers=user(7))
    assert cached(app)["url"] == URL


def test_failed_changes_do_not_touch_the_cache(app, client, user, link):
    other = user(8)
    path = f"/api/links/{link['id']}"
    client.patch(path, json={"url": "https://altro.example"}, headers=other)
    client.delete(path, headers=other)
    client.post("/api/links", json={"url": "https://altro.example", "slug": "prova"}, headers=other)
    assert cached(app)["url"] == URL


def test_service_works_without_redis(app, client, user, monkeypatch):
    monkeypatch.setitem(app.extensions, "redis", link_cache.connect("redis://127.0.0.1:1/0"))
    start = time.monotonic()
    response = client.post("/api/links", json={"url": URL}, headers=user())
    assert response.status_code == 201
    path = f"/api/links/{response.json['link']['id']}"
    assert client.patch(path, json={"expires_at": None}, headers=user()).status_code == 200
    assert client.delete(path, headers=user()).status_code == 204
    assert client.get("/readyz").status_code == 200
    assert time.monotonic() - start < 4
