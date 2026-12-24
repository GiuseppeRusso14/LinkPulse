import re

from flask import Blueprint, g, jsonify
from linkpulse_common.errors import ApiError, json_body
from linkpulse_common.tokens import create_token, login_required
from werkzeug.security import check_password_hash, generate_password_hash

from . import users

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+")
MAX_EMAIL = 254
MIN_PASSWORD = 8
MAX_PASSWORD = 128

# Confrontato quando l'email non esiste, così la risposta impiega lo stesso tempo
# e non rivela quali indirizzi sono registrati.
DUMMY_HASH = generate_password_hash("utente-inesistente")


def read_credentials():
    data = json_body()
    email, password = data.get("email"), data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        raise ApiError(400, "Email e password sono obbligatorie")
    if len(password) > MAX_PASSWORD:
        raise ApiError(400, f"La password può avere al massimo {MAX_PASSWORD} caratteri")
    return email.strip().lower(), password


def user_json(user):
    return {
        "id": user["id"],
        "email": user["email"],
        "created_at": user["created_at"].isoformat(),
    }


@bp.post("/register")
def register():
    email, password = read_credentials()
    if len(email) > MAX_EMAIL or not EMAIL_RE.fullmatch(email):
        raise ApiError(400, "Indirizzo email non valido")
    if len(password) < MIN_PASSWORD:
        raise ApiError(400, f"La password deve avere almeno {MIN_PASSWORD} caratteri")

    user = users.create(email, generate_password_hash(password))
    if user is None:
        raise ApiError(409, "Email già registrata")
    return jsonify(user=user_json(user), token=create_token(user["id"])), 201


@bp.post("/login")
def login():
    email, password = read_credentials()
    # Un'email in un formato non valido non può essere registrata: non serve cercarla.
    user = users.find_by_email(email) if EMAIL_RE.fullmatch(email) else None
    password_ok = check_password_hash(user["password_hash"] if user else DUMMY_HASH, password)
    if user is None or not password_ok:
        raise ApiError(401, "Email o password errate")
    return jsonify(user=user_json(user), token=create_token(user["id"]))


@bp.get("/me")
@login_required
def me():
    user = users.find_by_id(g.user_id)
    if user is None:
        raise ApiError(401, "Utente non più esistente")
    return jsonify(user=user_json(user))
