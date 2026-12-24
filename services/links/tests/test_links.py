from datetime import datetime, timedelta, timezone

import pytest

URL = "https://www.unict.it/it/didattica?anno=2026"


def tomorrow():
    return (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()


def create(client, headers, **data):
    return client.post("/api/links", json={"url": URL} | data, headers=headers)


def test_create_with_random_slug(client, user):
    response = create(client, user())
    assert response.status_code == 201
    link = response.json["link"]
    assert link["url"] == URL
    assert link["expires_at"] is None
    assert len(link["slug"]) == 7
    assert link["short_url"].endswith(f"/r/{link['slug']}")


def test_custom_slug_must_be_free(client, user):
    assert create(client, user(1), slug="tesi-2026").status_code == 201
    assert create(client, user(2), slug="tesi-2026").status_code == 409


def test_random_slug_collision_is_retried(client, user, monkeypatch):
    create(client, user(), slug="occupato")
    slugs = iter(["occupato", "libero1"])
    monkeypatch.setattr("app.routes.random_slug", lambda: next(slugs))
    assert create(client, user()).json["link"]["slug"] == "libero1"


@pytest.mark.parametrize("slug", ["ab", "x" * 51, "con spazio", "a/b", "città", "abc\n", 123, ""])
def test_invalid_slug(client, user, slug):
    assert create(client, user(), slug=slug).status_code == 400


@pytest.mark.parametrize(
    "url",
    [
        None,
        5,
        "",
        "www.unict.it",
        "javascript:alert(1)",
        "ftp://example.com/file",
        "http://",
        "http://[",
        "http://example.com:porta/",
        "http://example.com/a b",
        "http://example.com/\x00",
        "http://example.com/" + "a" * 2048,
    ],
)
def test_invalid_url(client, user, url):
    assert create(client, user(), url=url).status_code == 400


def test_url_cannot_be_another_short_link(app, client, user):
    base = app.config["PUBLIC_BASE_URL"]
    assert create(client, user(), url=f"{base}/r/abc").status_code == 400
    assert create(client, user(), url=f"{base}/altro").status_code == 201


@pytest.mark.parametrize(
    "expires_at",
    ["domani", "2020-01-01T00:00:00+00:00", "2099-01-01T00:00:00", "9999-12-31T23:59:59-10:00", 1],
)
def test_invalid_expiry(client, user, expires_at):
    assert create(client, user(), expires_at=expires_at).status_code == 400


def test_list_is_paginated_and_newest_first(client, user):
    for n in range(23):
        create(client, user(1), slug=f"link-{n}")
    create(client, user(2), slug="di-un-altro")

    first = client.get("/api/links", headers=user(1)).json
    assert first["total"] == 23
    assert [link["slug"] for link in first["links"]][:2] == ["link-22", "link-21"]
    assert len(first["links"]) == 20
    second = client.get("/api/links?page=2", headers=user(1)).json
    assert [link["slug"] for link in second["links"]] == ["link-2", "link-1", "link-0"]


@pytest.mark.parametrize("page", ["0", "-1", "abc", "9" * 30])
def test_unusual_page_numbers(client, user, page):
    assert client.get(f"/api/links?page={page}", headers=user()).status_code == 200


def test_update_only_given_fields(client, user):
    link = create(client, user(), expires_at=tomorrow()).json["link"]
    path = f"/api/links/{link['id']}"

    updated = client.patch(path, json={"url": "https://example.com"}, headers=user()).json["link"]
    assert updated["url"] == "https://example.com"
    assert updated["expires_at"] == link["expires_at"]

    updated = client.patch(path, json={"expires_at": None}, headers=user()).json["link"]
    assert updated["expires_at"] is None
    assert updated == client.get(path, headers=user()).json["link"]


@pytest.mark.parametrize("data", [{}, {"slug": "nuovo"}, {"url": URL, "user_id": 2}, {"url": "x"}])
def test_invalid_update(client, user, data):
    link = create(client, user()).json["link"]
    assert client.patch(f"/api/links/{link['id']}", json=data, headers=user()).status_code == 400


def test_delete(client, user):
    path = f"/api/links/{create(client, user()).json['link']['id']}"
    assert client.delete(path, headers=user()).status_code == 204
    assert client.delete(path, headers=user()).status_code == 404


def test_links_of_other_users_are_not_visible(client, user):
    path = f"/api/links/{create(client, user(1)).json['link']['id']}"
    other = user(2)
    assert client.get(path, headers=other).status_code == 404
    assert client.get(f"{path}/qr", headers=other).status_code == 404
    assert client.patch(path, json={"url": URL}, headers=other).status_code == 404
    assert client.delete(path, headers=other).status_code == 404
    assert client.get(path, headers=user(1)).status_code == 200


def test_authentication_is_required(client):
    assert client.get("/api/links").status_code == 401
    assert client.post("/api/links", json={"url": URL}).status_code == 401
    for method in (client.get, client.patch, client.delete):
        assert method("/api/links/1").status_code == 401
    assert client.get("/api/links/1/qr").status_code == 401


def test_huge_id_is_not_found(client, user):
    assert client.get(f"/api/links/{'9' * 30}", headers=user()).status_code == 404


def test_qr_code_is_a_png(client, user):
    link = create(client, user()).json["link"]
    response = client.get(f"/api/links/{link['id']}/qr", headers=user())
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert response.data.startswith(b"\x89PNG")
