import uuid
from datetime import datetime, timezone

from flask import Blueprint, current_app, redirect, render_template, request

from .resolver import LinksUnavailable, resolve

bp = Blueprint("redirect", __name__)


def message(status, title, text):
    return render_template("message.html", title=title, text=text), status


def is_expired(link):
    expires_at = link["expires_at"]
    return expires_at is not None and datetime.fromisoformat(expires_at) <= datetime.now(timezone.utc)


def click_event(link):
    """Dati del click. L'indirizzo IP non viene raccolto, perché è un dato personale."""
    return {
        # Se il messaggio arriva due volte, analytics-service lo riconosce dall'id.
        "id": str(uuid.uuid4()),
        "link_id": link["id"],
        "user_id": link["user_id"],
        "clicked_at": datetime.now(timezone.utc).isoformat(),
        "user_agent": request.headers.get("User-Agent", "")[:512],
        "referrer": request.headers.get("Referer", "")[:2048],
    }


@bp.get("/r/<slug>")
def follow(slug):
    try:
        link = resolve(slug)
    except LinksUnavailable as error:
        current_app.logger.error("links-service non disponibile: %s", error)
        return message(503, "Servizio non disponibile", "Riprova tra qualche istante.")
    if link is None:
        return message(404, "Link non trovato", "Questo link non esiste o è stato eliminato.")
    if is_expired(link):
        return message(410, "Link scaduto", "Questo link non è più attivo.")

    # Una richiesta HEAD controlla il link senza aprirlo: non è un click.
    if request.method == "GET":
        current_app.extensions["publisher"].publish(click_event(link))

    # 302 e no-store: il browser deve tornare qui a ogni click, altrimenti non si conta.
    response = redirect(link["url"], code=302)
    response.headers["Cache-Control"] = "no-store"
    return response
