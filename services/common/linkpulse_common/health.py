"""Endpoint usati dalle probe di Kubernetes."""

from flask import Blueprint, current_app, jsonify


def init_app(app, checks):
    """Registra /healthz e /readyz.

    checks: dizionario nome -> funzione che solleva un'eccezione se la
    dipendenza (database, cache, coda) non è raggiungibile.
    """
    bp = Blueprint("health", __name__)

    @bp.get("/healthz")
    def healthz():
        # Liveness: dice solo che il processo risponde. Non controlla le dipendenze,
        # altrimenti un database fermo farebbe riavviare tutti i pod.
        return jsonify(status="ok")

    @bp.get("/readyz")
    def readyz():
        # Readiness: se una dipendenza manca, il pod viene tolto dal Service.
        results = {}
        for name, check in checks.items():
            try:
                check()
                results[name] = "ok"
            except Exception:
                current_app.logger.warning("Dipendenza non raggiungibile: %s", name)
                results[name] = "non raggiungibile"
        ready = all(result == "ok" for result in results.values())
        return jsonify(status="ok" if ready else "non pronto", checks=results), 200 if ready else 503

    app.register_blueprint(bp)
