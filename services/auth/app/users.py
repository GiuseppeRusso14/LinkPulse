"""Query sulla tabella degli utenti."""

from linkpulse_common.db import connection


def create(email, password_hash):
    """Inserisce l'utente; restituisce None se l'email è già registrata."""
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO auth.users (email, password_hash)
            VALUES (%s, %s)
            ON CONFLICT (email) DO NOTHING
            RETURNING id, email, created_at
            """,
            (email, password_hash),
        ).fetchone()


def find_by_email(email):
    with connection() as conn:
        return conn.execute(
            "SELECT id, email, password_hash, created_at FROM auth.users WHERE email = %s",
            (email,),
        ).fetchone()


def find_by_id(user_id):
    with connection() as conn:
        return conn.execute(
            "SELECT id, email, created_at FROM auth.users WHERE id = %s",
            (user_id,),
        ).fetchone()
