"""Creazione e verifica dei token JWT.

Il token è firmato con una chiave condivisa (HS256): auth-service lo rilascia,
gli altri servizi lo verificano da soli, senza chiamare auth-service.
"""

from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request

from . import config
from .errors import ApiError

ALGORITHM = "HS256"
MIN_SECRET_BYTES = 32


def init_app(app):
    secret = config.required("JWT_SECRET")
    if len(secret.encode()) < MIN_SECRET_BYTES:
        raise config.ConfigError(f"JWT_SECRET deve essere lunga almeno {MIN_SECRET_BYTES} byte")
    app.config["JWT_SECRET"] = secret
    app.config["JWT_TTL_MINUTES"] = config.integer("JWT_TTL_MINUTES", 60)


def create_token(user_id):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=current_app.config["JWT_TTL_MINUTES"]),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm=ALGORITHM)


def verify_token(token):
    """Restituisce l'id dell'utente, oppure solleva un errore 401."""
    try:
        payload = jwt.decode(
            token,
            current_app.config["JWT_SECRET"],
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise ApiError(401, "Token non valido o scaduto") from None


def login_required(view):
    """Protegge un endpoint: l'id dell'utente autenticato è in g.user_id."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise ApiError(401, "Autenticazione richiesta")
        g.user_id = verify_token(token.strip())
        return view(*args, **kwargs)

    return wrapper
