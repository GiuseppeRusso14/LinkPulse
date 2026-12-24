"""Riempie l'account demo con link di esempio e click SIMULATI degli ultimi 60 giorni.

I link si creano dall'API, come farebbe un utente. I click si pubblicano su RabbitMQ
con lo stesso formato di redirect-service ed è analytics-service a salvarli.
Si può eseguire più volte: i click già presenti non vengono aggiunti di nuovo.
Con --rigenera i link di esempio vengono ricreati, con click aggiornati a oggi.
"""

import json
import random
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

import pika
import psycopg
import requests
from linkpulse_common import click_queue, config

GATEWAY = config.required("GATEWAY_URL").rstrip("/")
DAYS = 60
NOW = datetime.now(timezone.utc)

IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1"
ANDROID = "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 Chrome/140.0 Mobile Safari/537.36"
SAMSUNG = "Mozilla/5.0 (Linux; Android 14; SM-S901B) AppleWebKit/537.36 SamsungBrowser/28.0 Chrome/130.0 Mobile Safari/537.36"
TABLET = "Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Safari/604.1"
WINDOWS = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0 Safari/537.36"
EDGE = WINDOWS + " Edg/140.0"
MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/18.0 Safari/605.1.15"
FIREFOX = "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0"
WHATSAPP = "WhatsApp/2.24"

MOBILE = {IPHONE: 34, ANDROID: 30, SAMSUNG: 12, TABLET: 4, WINDOWS: 9, MAC: 6, WHATSAPP: 5}
DESKTOP = {WINDOWS: 36, MAC: 18, FIREFOX: 16, EDGE: 12, ANDROID: 9, IPHONE: 9}


# Andamento nel tempo: peso di un giorno, dove 0 è il primo e 1 è oggi.
def growing(t):
    return 0.2 + 1.8 * t**2


def steady(t):
    return 1.0


def launch(t):
    """Un picco quando il link viene condiviso, poi un calo graduale."""
    return 0.0 if t < 0.55 else 0.15 + 3 * 2.718 ** (-12 * (t - 0.55))


LINKS = [
    {
        "slug": "sistemi-cloud",
        "url": "https://web.dmi.unict.it/corsi/lm-18/insegnamenti?seuid=1E3E44C9-8B36-4058-8FF8-6FFAC5E9F3EF",
        "clicks": 920, "trend": growing, "devices": MOBILE,
        "referrers": {"https://studium.unict.it/": 38, "": 34, "https://www.google.com/": 18, "https://www.instagram.com/": 10},
    },
    {
        "slug": "linkpulse-github",
        "url": "https://github.com/GiuseppeRusso14/LinkPulse",
        "clicks": 430, "trend": launch, "devices": DESKTOP,
        "referrers": {"https://www.linkedin.com/": 45, "": 25, "https://github.com/": 20, "https://t.co/": 10},
    },
    {
        "slug": "informatica-lm18",
        "url": "https://web.dmi.unict.it/corsi/lm-18",
        "clicks": 610, "trend": steady, "devices": MOBILE,
        "referrers": {"https://www.google.com/": 44, "https://www.unict.it/": 26, "": 22, "https://www.facebook.com/": 8},
    },
    {
        "slug": "guida-kubernetes",
        "url": "https://kubernetes.io/docs/home/",
        "clicks": 280, "trend": steady, "devices": DESKTOP,
        "referrers": {"": 40, "https://studium.unict.it/": 35, "https://www.google.com/": 25},
    },
    {
        "slug": "aws-academy",
        "url": "https://aws.amazon.com/training/awsacademy/",
        "clicks": 190, "trend": growing, "devices": DESKTOP,
        "referrers": {"https://studium.unict.it/": 55, "": 30, "https://www.bing.com/": 15},
    },
    {
        "slug": "seminario-esempio",
        "url": "https://www.unict.it/",
        "clicks": 150, "trend": launch, "devices": MOBILE, "expired_days_ago": 5,
        "referrers": {"https://www.instagram.com/": 60, "": 30, "https://www.facebook.com/": 10},
    },
]


def call(method, path, token=None, **body):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return requests.request(method, GATEWAY + path, json=body or None, headers=headers, timeout=10)


def sign_in():
    account = {"email": config.required("DEMO_EMAIL"), "password": config.required("DEMO_PASSWORD")}
    response = call("POST", "/api/auth/login", **account)
    if response.status_code == 401:
        response = call("POST", "/api/auth/register", **account)
    if not response.ok:
        sys.exit(f"Accesso all'account demo non riuscito: {response.text}")
    return response.json()["token"], response.json()["user"]["id"]


def existing_links(token):
    links, page = {}, 1
    while True:
        data = call("GET", f"/api/links?page={page}", token).json()
        links.update({link["slug"]: link["id"] for link in data["links"]})
        if page * data["page_size"] >= data["total"]:
            return links
        page += 1


def create_link(token, spec):
    body = {"slug": spec["slug"], "url": spec["url"]}
    if "expired_days_ago" in spec:
        # L'API accetta solo scadenze future: questa passa dopo pochi secondi.
        body["expires_at"] = (datetime.now(timezone.utc) + timedelta(seconds=3)).isoformat()
    response = call("POST", "/api/links", token, **body)
    if not response.ok:
        sys.exit(f"Link {spec['slug']} non creato: {response.text}")
    return response.json()["link"]["id"]


def backdate(link_id, spec):
    """Porta nel passato la data di creazione, altrimenti i click sarebbero precedenti al link."""
    expired = spec.get("expired_days_ago")
    with psycopg.connect(
        host=config.required("DB_HOST"),
        port=config.integer("DB_PORT", 5432),
        dbname=config.required("DB_NAME"),
        user=config.required("DB_USER"),
        password=config.required("DB_PASSWORD"),
    ) as conn:
        conn.execute(
            "UPDATE links.links SET created_at = %s, expires_at = coalesce(%s, expires_at) WHERE id = %s",
            (NOW - timedelta(days=DAYS), NOW - timedelta(days=expired) if expired else None, link_id),
        )


def click_times(rng, spec):
    """Istanti dei click: seguono l'andamento scelto, con meno traffico di notte e nel fine settimana."""
    start = NOW - timedelta(days=DAYS)
    end = NOW - timedelta(days=spec.get("expired_days_ago", 0))
    hours = [start + timedelta(hours=h) for h in range(DAYS * 24) if start + timedelta(hours=h + 1) <= end]
    weights = [
        spec["trend"]((hour - start) / (NOW - start))
        * (0.55 if hour.weekday() >= 5 else 1)
        * (0.1 if hour.hour < 6 else 1)
        for hour in hours
    ]
    # Una variazione diversa per ogni giorno, come nel traffico reale.
    noise = [rng.uniform(0.6, 1.4) for _ in range(DAYS + 1)]
    weights = [weight * noise[(hour - start).days] for hour, weight in zip(hours, weights)]
    chosen = rng.choices(hours, weights, k=spec["clicks"])
    return [hour + timedelta(seconds=rng.randrange(3600)) for hour in chosen]


def pick(rng, options):
    return rng.choices(list(options), list(options.values()))[0]


def click_events(link_id, user_id, spec):
    rng = random.Random(spec["slug"])
    for number, clicked_at in enumerate(click_times(rng, spec)):
        yield {
            # Id ricavato dal link e dal numero del click: rieseguendo lo script resta lo stesso.
            "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"demo/{link_id}/{number}")),
            "link_id": link_id,
            "user_id": user_id,
            "clicked_at": clicked_at.isoformat(),
            "user_agent": pick(rng, spec["devices"]),
            "referrer": pick(rng, spec["referrers"]),
        }


def main():
    token, user_id = sign_in()
    links = existing_links(token)
    if "--rigenera" in sys.argv[1:]:
        for spec in LINKS:
            if spec["slug"] in links:
                call("DELETE", f"/api/links/{links.pop(spec['slug'])}", token)
    connection = pika.Connection(click_queue.connection_parameters())
    channel = connection.channel()
    click_queue.declare(channel)

    expected = {}
    # In ordine inverso, così il link più interessante è il primo dell'elenco.
    for spec in reversed(LINKS):
        link_id = links.get(spec["slug"])
        if link_id is None:
            link_id = create_link(token, spec)
            backdate(link_id, spec)
        for event in click_events(link_id, user_id, spec):
            channel.basic_publish(click_queue.exchange_name(), "", json.dumps(event).encode())
        expected[link_id] = spec["clicks"]
    connection.close()

    # Si aspetta che il worker di analytics-service abbia salvato tutto.
    ids = ",".join(map(str, expected))
    for _ in range(60):
        totals = call("GET", f"/api/analytics/totals?ids={ids}", token).json()["totals"]
        if all(row["clicks"] >= expected[row["link_id"]] for row in totals):
            print(f"Account demo pronto: {len(expected)} link, {sum(expected.values())} click simulati")
            return
        time.sleep(0.5)
    sys.exit("I click non sono ancora stati salvati tutti: controllare analytics-worker")


if __name__ == "__main__":
    main()
