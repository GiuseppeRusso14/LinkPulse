import json

import pytest
from app import events, user_agent

SAFARI = "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0"
CHROME = "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0"


@pytest.mark.parametrize(
    "text, expected",
    [
        (f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) {SAFARI} Safari/605.1.15", ("Computer", "Safari")),
        (f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) {CHROME} Safari/537.36", ("Computer", "Chrome")),
        (f"Mozilla/5.0 (Windows NT 10.0) {CHROME} Safari/537.36 Edg/140.0", ("Computer", "Edge")),
        (f"Mozilla/5.0 (X11; Linux x86_64) {CHROME} Safari/537.36 OPR/120.0", ("Computer", "Opera")),
        ("Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0", ("Computer", "Firefox")),
        (f"Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) {SAFARI} Mobile/15E148 Safari/604.1", ("Smartphone", "Safari")),
        ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) CriOS/140.0 Mobile/15E148 Safari/604.1", ("Smartphone", "Chrome")),
        (f"Mozilla/5.0 (Linux; Android 15; Pixel 9) {CHROME} Mobile Safari/537.36", ("Smartphone", "Chrome")),
        (f"Mozilla/5.0 (Linux; Android 15; SM-X200) {CHROME} Safari/537.36", ("Tablet", "Chrome")),
        (f"Mozilla/5.0 (Linux; Android 14; SM-S901B) SamsungBrowser/28.0 {CHROME} Mobile Safari/537.36", ("Smartphone", "Samsung Internet")),
        ("Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", ("Bot", "Altro")),
        ("WhatsApp/2.23.20.0", ("Bot", "Altro")),
        ("curl/8.7.1", ("Bot", "Altro")),
        ("", ("Altro", "Altro")),
    ],
)
def test_user_agent(text, expected):
    assert user_agent.parse(text) == expected


@pytest.mark.parametrize(
    "referrer, site",
    [
        ("https://www.google.com/search?q=privato", "google.com"),
        ("https://L.Instagram.com/", "l.instagram.com"),
        ("android-app://com.google.android.gm/", "com.google.android.gm"),
        ("", None),
        ("non un indirizzo", None),
        ("http://[", None),
    ],
)
def test_only_the_site_of_the_referrer_is_kept(referrer, site):
    assert events.referrer_site(referrer) == site


@pytest.mark.parametrize(
    "changes",
    [
        {"id": "non-un-uuid"},
        {"id": None},
        {"link_id": "abc"},
        {"user_id": None},
        {"clicked_at": "ieri"},
        {"clicked_at": "2026-12-24T10:00:00"},
        {"user_agent": None},
        {"referrer": 5},
    ],
)
def test_invalid_events(event, changes):
    with pytest.raises(events.InvalidEvent):
        events.parse(json.dumps(event(**changes)))


@pytest.mark.parametrize("body", [b"", b"non json", b"[]", b"null", b"{}", b"\xff\xfe\xfd"])
def test_messages_that_are_not_events(body):
    with pytest.raises(events.InvalidEvent):
        events.parse(body)
