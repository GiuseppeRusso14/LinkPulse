from datetime import datetime, timedelta, timezone

import pytest
from linkpulse_common import link_cache


def in_minutes(minutes):
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()


def test_redirect_and_click_event(client, fake_links, queue):
    fake_links.add("prova", url="https://example.com/pagina?a=1&b=2")
    headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.google.com/"}
    response = client.get("/r/prova", headers=headers)
    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com/pagina?a=1&b=2"
    assert response.headers["Cache-Control"] == "no-store"

    event, properties = queue.next()
    assert event["link_id"] == 1
    assert event["user_id"] == 7
    assert event["user_agent"] == "Mozilla/5.0"
    assert event["referrer"] == "https://www.google.com/"
    assert datetime.fromisoformat(event["clicked_at"]).tzinfo is not None
    assert properties.message_id == event["id"]
    assert properties.delivery_mode == 2
    assert "ip" not in event


def test_every_click_has_its_own_event(client, fake_links, queue):
    fake_links.add("prova")
    for _ in range(3):
        client.get("/r/prova")
    ids = {queue.next()[0]["id"] for _ in range(3)}
    assert len(ids) == 3


def test_links_service_is_called_only_on_a_miss(client, fake_links):
    fake_links.add("prova")
    for _ in range(3):
        assert client.get("/r/prova").status_code == 302
    assert fake_links.calls == 1


def test_unknown_link(client, fake_links, queue):
    for _ in range(2):
        response = client.get("/r/inesistente")
        assert response.status_code == 404
        assert "Link non trovato" in response.text
    assert fake_links.calls == 1
    assert queue.next(timeout=0.3) == (None, None)


@pytest.mark.parametrize("slug", ["ab", "a" * 51, "a.b.c", "%00abc", "..%2F..%2Fhealthz", "%ff%fe%fd"])
def test_malformed_slug_does_not_reach_links_service(client, fake_links, slug):
    assert client.get(f"/r/{slug}").status_code == 404
    assert fake_links.calls == 0


def test_deleted_link_is_not_asked_again(app, client, fake_links):
    fake_links.add("prova")
    with app.app_context():
        link_cache.mark_deleted("prova")
    assert client.get("/r/prova").status_code == 404
    assert fake_links.calls == 0


def test_a_newer_value_in_cache_is_not_overwritten(app, client, fake_links):
    """links-service aggiorna il link mentre il redirect ne sta leggendo la versione vecchia."""
    old = {"id": 1, "user_id": 7, "url": "https://example.com/vecchio", "expires_at": None}
    with app.app_context():
        link_cache.store("prova", old | {"url": "https://example.com/nuovo"})
        link_cache.store_if_absent("prova", old)
        assert link_cache.get("prova")["url"] == "https://example.com/nuovo"
        link_cache.mark_deleted("prova")
        link_cache.store_if_absent("prova", old)
        assert link_cache.get("prova") is None


def test_expired_link(client, fake_links, queue):
    fake_links.add("scaduto", expires_at=in_minutes(-1))
    fake_links.add("valido", expires_at=in_minutes(5))
    assert client.get("/r/scaduto").status_code == 410
    assert queue.next(timeout=0.3) == (None, None)
    assert client.get("/r/valido").status_code == 302


def test_head_is_not_a_click(client, fake_links, queue):
    fake_links.add("prova")
    assert client.head("/r/prova").status_code == 302
    assert queue.next(timeout=0.3) == (None, None)


def test_non_ascii_address(client, fake_links):
    fake_links.add("prova", url="https://example.com/città?q=è")
    location = client.get("/r/prova").headers["Location"]
    assert location == "https://example.com/citt%C3%A0?q=%C3%A8"


def test_health(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200
