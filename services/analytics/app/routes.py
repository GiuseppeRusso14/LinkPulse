from flask import Blueprint, current_app, g, jsonify, request
from linkpulse_common.errors import ApiError
from linkpulse_common.tokens import login_required

from . import clicks

bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")

DEFAULT_DAYS = 30
MAX_DAYS = 365
MAX_IDS = 100
MAX_ID = 2**63 - 1  # limite del tipo BIGINT


@bp.get("/totals")
@login_required
def totals():
    """Click totali di più link, per l'elenco: /totals?ids=1,2,3"""
    try:
        ids = [int(value) for value in request.args.get("ids", "").split(",")]
    except ValueError:
        raise ApiError(400, "ids deve essere un elenco di numeri separati da virgole") from None
    if len(ids) > MAX_IDS or any(not 0 <= link_id <= MAX_ID for link_id in ids):
        raise ApiError(400, "Elenco di link non valido")
    # Ogni link richiesto compare nella risposta, anche con zero click.
    result = dict.fromkeys(ids, 0)
    for row in clicks.totals(g.user_id, ids):
        result[row["link_id"]] = row["clicks"]
    return jsonify(totals=[{"link_id": key, "clicks": value} for key, value in result.items()])


@bp.get("/links/<int:link_id>")
@login_required
def link_stats(link_id):
    """Statistiche di un link. Per un link altrui o inesistente i conteggi sono a zero."""
    days = request.args.get("days", DEFAULT_DAYS, type=int)
    if not 1 <= days <= MAX_DAYS:
        raise ApiError(400, f"days deve essere compreso tra 1 e {MAX_DAYS}")
    if link_id > MAX_ID:
        raise ApiError(404, "Link non trovato")
    stats = clicks.link_stats(g.user_id, link_id, days, current_app.config["STATS_TIMEZONE"])
    return jsonify(link_id=link_id, days=days, **stats)
