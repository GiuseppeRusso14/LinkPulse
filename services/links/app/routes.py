import io

import segno
from flask import Blueprint, Response, current_app, g, jsonify, request
from linkpulse_common import link_cache
from linkpulse_common.errors import ApiError, json_body
from linkpulse_common.tokens import login_required

from . import links
from .internal import resolution
from .validation import check_expiry, check_slug, check_url, random_slug

bp = Blueprint("links", __name__, url_prefix="/api/links")

PAGE_SIZE = 20
MAX_PAGE = 1_000_000
SLUG_ATTEMPTS = 5

# Campi modificabili e relativo controllo. Lo slug non si può cambiare:
# i link già condivisi smetterebbero di funzionare.
EDITABLE = {"url": check_url, "expires_at": check_expiry}


def short_url(slug):
    return f"{current_app.config['PUBLIC_BASE_URL']}/r/{slug}"


def link_json(link):
    return {
        "id": link["id"],
        "slug": link["slug"],
        "short_url": short_url(link["slug"]),
        "url": link["url"],
        "expires_at": link["expires_at"].isoformat() if link["expires_at"] else None,
        "created_at": link["created_at"].isoformat(),
    }


def found(link):
    if link is None:
        raise ApiError(404, "Link non trovato")
    return link


def insert(url, expires_at, custom_slug):
    if custom_slug is not None:
        link = links.create(g.user_id, check_slug(custom_slug), url, expires_at)
        if link is None:
            raise ApiError(409, "Questo nome è già in uso")
        return link
    # Una collisione tra slug casuali è molto rara: basta riprovare.
    for _ in range(SLUG_ATTEMPTS):
        link = links.create(g.user_id, random_slug(), url, expires_at)
        if link:
            return link
    raise ApiError(503, "Impossibile generare il link, riprovare")


@bp.post("")
@login_required
def create():
    data = json_body()
    url = check_url(data.get("url"))
    expires_at = check_expiry(data.get("expires_at"))
    link = insert(url, expires_at, data.get("slug"))
    link_cache.store(link["slug"], resolution(link))
    return jsonify(link=link_json(link)), 201


@bp.get("")
@login_required
def index():
    page = min(max(request.args.get("page", 1, type=int), 1), MAX_PAGE)
    rows, total = links.list_by_user(g.user_id, PAGE_SIZE, (page - 1) * PAGE_SIZE)
    return jsonify(
        links=[link_json(row) for row in rows], total=total, page=page, page_size=PAGE_SIZE
    )


@bp.get("/<int:link_id>")
@login_required
def show(link_id):
    return jsonify(link=link_json(found(links.find(g.user_id, link_id))))


@bp.patch("/<int:link_id>")
@login_required
def update(link_id):
    data = json_body()
    if not data or not data.keys() <= EDITABLE.keys():
        raise ApiError(400, "Si possono modificare solo l'indirizzo e la scadenza")
    changes = {name: EDITABLE[name](value) for name, value in data.items()}
    link = found(links.update(g.user_id, link_id, changes))
    link_cache.store(link["slug"], resolution(link))
    return jsonify(link=link_json(link))


@bp.delete("/<int:link_id>")
@login_required
def delete(link_id):
    slug = found(links.delete(g.user_id, link_id))
    link_cache.mark_deleted(slug)
    return "", 204


@bp.get("/<int:link_id>/qr")
@login_required
def qr_code(link_id):
    link = found(links.find(g.user_id, link_id))
    image = io.BytesIO()
    segno.make(short_url(link["slug"]), error="m", micro=False).save(image, kind="png", scale=8)
    return Response(image.getvalue(), mimetype="image/png")
