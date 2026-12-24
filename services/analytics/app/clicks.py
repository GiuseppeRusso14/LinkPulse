"""Query sulla tabella dei click."""

from linkpulse_common.db import connection

TOP_REFERRERS = 10

# Inizio del periodo: la mezzanotte, nel fuso orario scelto, del primo giorno.
PERIOD = """
    user_id = %(user_id)s AND link_id = %(link_id)s
    AND clicked_at >= (((now() AT TIME ZONE %(tz)s)::date - (%(days)s - 1))::timestamp
                       AT TIME ZONE %(tz)s)
"""


def save(click):
    """Salva il click. Restituisce False se era già presente."""
    with connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO analytics.clicks
                (id, link_id, user_id, clicked_at, device, browser, referrer)
            VALUES (%(id)s, %(link_id)s, %(user_id)s, %(clicked_at)s,
                    %(device)s, %(browser)s, %(referrer)s)
            ON CONFLICT (id) DO NOTHING
            """,
            click,
        )
        return cursor.rowcount == 1


def totals(user_id, link_ids):
    """Numero di click di ciascun link indicato; mancano quelli senza click."""
    with connection() as conn:
        return conn.execute(
            """
            SELECT link_id, count(*) AS clicks
            FROM analytics.clicks
            WHERE user_id = %s AND link_id = ANY(%s)
            GROUP BY link_id
            """,
            (user_id, link_ids),
        ).fetchall()


def link_stats(user_id, link_id, days, tz):
    """Statistiche di un link negli ultimi giorni, oggi compreso."""
    params = {"user_id": user_id, "link_id": link_id, "days": days, "tz": tz}
    with connection() as conn:

        def rows(query):
            return conn.execute(query, params).fetchall()

        return {
            "total": rows(
                """
                SELECT count(*) AS clicks FROM analytics.clicks
                WHERE user_id = %(user_id)s AND link_id = %(link_id)s
                """
            )[0]["clicks"],
            # generate_series produce tutti i giorni, anche quelli senza click.
            "by_day": rows(
                f"""
                WITH counts AS (
                    SELECT (clicked_at AT TIME ZONE %(tz)s)::date AS day, count(*) AS clicks
                    FROM analytics.clicks WHERE {PERIOD} GROUP BY 1
                )
                SELECT to_char(d, 'YYYY-MM-DD') AS day, coalesce(clicks, 0) AS clicks
                FROM generate_series(
                    ((now() AT TIME ZONE %(tz)s)::date - (%(days)s - 1))::timestamp,
                    (now() AT TIME ZONE %(tz)s)::date::timestamp,
                    interval '1 day'
                ) AS d
                LEFT JOIN counts ON counts.day = d::date
                ORDER BY d
                """
            ),
            "devices": rows(
                f"""
                SELECT device AS name, count(*) AS clicks
                FROM analytics.clicks WHERE {PERIOD} GROUP BY 1 ORDER BY 2 DESC, 1
                """
            ),
            "browsers": rows(
                f"""
                SELECT browser AS name, count(*) AS clicks
                FROM analytics.clicks WHERE {PERIOD} GROUP BY 1 ORDER BY 2 DESC, 1
                """
            ),
            # name è nullo quando il browser non indica la provenienza (accesso diretto).
            "referrers": rows(
                f"""
                SELECT referrer AS name, count(*) AS clicks
                FROM analytics.clicks WHERE {PERIOD} GROUP BY 1 ORDER BY 2 DESC, 1
                LIMIT {TOP_REFERRERS}
                """
            ),
        }
