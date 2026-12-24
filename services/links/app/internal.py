"""Endpoint per redirect-service, non raggiungibile dall'esterno.

L'Ingress instrada solo i percorsi /api: /internal si può chiamare
soltanto dall'interno del cluster.
"""

from flask import Blueprint, jsonify
from linkpulse_common.errors import ApiError
from linkpulse_common.slugs import SLUG_RE

from . import links

bp = Blueprint("internal", __name__, url_prefix="/internal/links")


def resolution(link):
    """Dati che servono per il redirect: gli stessi salvati in cache."""
    return {
        "id": link["id"],
        "user_id": link["user_id"],
        "url": link["url"],
        "expires_at": link["expires_at"].isoformat() if link["expires_at"] else None,
    }


@bp.get("/<slug>")
def resolve(slug):
    link = links.find_by_slug(slug) if SLUG_RE.fullmatch(slug) else None
    if link is None:
        raise ApiError(404, "Link non trovato")
    return jsonify(resolution(link))
