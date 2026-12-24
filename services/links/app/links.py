"""Query sulla tabella dei link.

Le operazioni dell'utente filtrano sempre per user_id: un link di un altro
utente risulta semplicemente inesistente.
"""

from linkpulse_common.db import connection
from psycopg import sql


def create(user_id, slug, url, expires_at):
    """Inserisce il link; restituisce None se lo slug è già usato."""
    with connection() as conn:
        return conn.execute(
            """
            INSERT INTO links.links (user_id, slug, url, expires_at)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (slug) DO NOTHING
            RETURNING *
            """,
            (user_id, slug, url, expires_at),
        ).fetchone()


def list_by_user(user_id, limit, offset):
    """Restituisce una pagina di link, dal più recente, e il numero totale."""
    with connection() as conn:
        rows = conn.execute(
            "SELECT * FROM links.links WHERE user_id = %s ORDER BY id DESC LIMIT %s OFFSET %s",
            (user_id, limit, offset),
        ).fetchall()
        total = conn.execute(
            "SELECT count(*) AS total FROM links.links WHERE user_id = %s", (user_id,)
        ).fetchone()["total"]
    return rows, total


def find(user_id, link_id):
    with connection() as conn:
        return conn.execute(
            "SELECT * FROM links.links WHERE id = %s AND user_id = %s", (link_id, user_id)
        ).fetchone()


def find_by_slug(slug):
    with connection() as conn:
        return conn.execute("SELECT * FROM links.links WHERE slug = %s", (slug,)).fetchone()


def update(user_id, link_id, changes):
    """Aggiorna solo i campi indicati in changes (nome della colonna -> valore)."""
    assignments = sql.SQL(", ").join(
        sql.SQL("{} = {}").format(sql.Identifier(name), sql.Placeholder(name)) for name in changes
    )
    query = sql.SQL(
        "UPDATE links.links SET {} WHERE id = %(link_id)s AND user_id = %(user_id)s RETURNING *"
    ).format(assignments)
    with connection() as conn:
        return conn.execute(query, {**changes, "link_id": link_id, "user_id": user_id}).fetchone()


def delete(user_id, link_id):
    """Elimina il link e ne restituisce lo slug, oppure None se non esiste."""
    with connection() as conn:
        row = conn.execute(
            "DELETE FROM links.links WHERE id = %s AND user_id = %s RETURNING slug",
            (link_id, user_id),
        ).fetchone()
    return row["slug"] if row else None
