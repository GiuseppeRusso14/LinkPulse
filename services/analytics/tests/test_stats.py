import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from app import clicks, events

ROME = ZoneInfo("Europe/Rome")


@pytest.fixture
def save(app, client, event):
    def save_event(**changes):
        with app.app_context():
            return clicks.save(events.parse(json.dumps(event(**changes))))

    return save_event


def stats(client, headers, link_id=1, query=""):
    return client.get(f"/api/analytics/links/{link_id}{query}", headers=headers)


def test_statistics_of_a_link(client, user, save):
    iphone = "Mozilla/5.0 (iPhone) Version/18.0 Mobile/15E148 Safari/604.1"
    save()
    save(referrer="https://www.google.com/")
    save(referrer="https://google.com/search", user_agent=iphone)

    data = stats(client, user()).json
    assert data["total"] == 3
    assert data["devices"] == [{"name": "Computer", "clicks": 2}, {"name": "Smartphone", "clicks": 1}]
    assert data["browsers"] == [{"name": "Chrome", "clicks": 2}, {"name": "Safari", "clicks": 1}]
    assert data["referrers"] == [{"name": "google.com", "clicks": 2}, {"name": None, "clicks": 1}]


def test_days_without_clicks_are_included(client, user, save):
    noon = datetime.now(ROME).replace(hour=12, minute=0, second=0, microsecond=0)
    save(clicked_at=noon.isoformat())
    save(clicked_at=(noon - timedelta(days=2)).isoformat())
    save(clicked_at=(noon - timedelta(days=10)).isoformat())

    data = stats(client, user(), query="?days=4").json
    expected = [(noon - timedelta(days=n)).date().isoformat() for n in (3, 2, 1, 0)]
    assert [row["day"] for row in data["by_day"]] == expected
    assert [row["clicks"] for row in data["by_day"]] == [0, 1, 0, 1]
    assert data["total"] == 3
    assert sum(row["clicks"] for row in data["devices"]) == 2


def test_days_follow_the_local_time_zone(client, user, save):
    """Le 00:30 in Italia sono ancora il giorno prima in UTC."""
    yesterday = datetime.now(ROME) - timedelta(days=1)
    local = yesterday.replace(hour=0, minute=30, second=0, microsecond=0)
    assert local.astimezone(timezone.utc).date() < local.date()
    save(clicked_at=local.astimezone(timezone.utc).isoformat())
    by_day = stats(client, user(), query="?days=2").json["by_day"]
    assert by_day[0] == {"day": local.date().isoformat(), "clicks": 1}


def test_same_event_is_counted_once(client, user, save, event):
    event_id = event()["id"]
    assert save(id=event_id) is True
    assert save(id=event_id) is False
    assert stats(client, user()).json["total"] == 1


def test_statistics_of_other_users_are_not_visible(client, user, save):
    save(user_id=7)
    assert stats(client, user(8)).json["total"] == 0
    response = client.get("/api/analytics/totals?ids=1", headers=user(8))
    assert response.json["totals"] == [{"link_id": 1, "clicks": 0}]


def test_totals_of_several_links(client, user, save):
    save(link_id=1)
    save(link_id=1)
    save(link_id=3)
    response = client.get("/api/analytics/totals?ids=1,2,3", headers=user())
    assert response.json["totals"] == [
        {"link_id": 1, "clicks": 2},
        {"link_id": 2, "clicks": 0},
        {"link_id": 3, "clicks": 1},
    ]


@pytest.mark.parametrize("ids", ["", "a", "1,,2", "-1", "9" * 30, ",".join(["1"] * 101)])
def test_invalid_ids(client, user, ids):
    assert client.get(f"/api/analytics/totals?ids={ids}", headers=user()).status_code == 400


@pytest.mark.parametrize("days", ["0", "-5", "366"])
def test_invalid_period(client, user, days):
    assert stats(client, user(), query=f"?days={days}").status_code == 400


def test_longest_period_and_huge_id(client, user):
    assert len(stats(client, user(), query="?days=365").json["by_day"]) == 365
    assert stats(client, user(), link_id="9" * 30).status_code == 404


def test_authentication_is_required(client):
    assert client.get("/api/analytics/links/1").status_code == 401
    assert client.get("/api/analytics/totals?ids=1").status_code == 401


def test_health(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").json["checks"] == {"database": "ok"}
