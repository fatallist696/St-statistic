"""Whitelisted dashboard reports; frontend never sends raw SQL."""
from app.db import fetch_all

# %s accepts a PostgreSQL bigint[] supplied by psycopg as a Python list.
REPORT_QUERIES = {
    "overview": """
        SELECT app_id,name,app_type,release_date,is_free,developer,
               publisher,metacritic_score
        FROM games WHERE app_id = ANY(%s) ORDER BY name
    """,
    "online": """
        SELECT g.app_id,g.name,h.player_count,h.collected_at
        FROM game_player_history h JOIN games g ON g.app_id=h.app_id
        WHERE g.app_id = ANY(%s) ORDER BY h.collected_at
    """,
    "reviews": """
        SELECT g.name,COUNT(*) AS total,
               COUNT(*) FILTER (WHERE r.recommended=TRUE) AS positive,
               COUNT(*) FILTER (WHERE r.recommended=FALSE) AS negative,
               ROUND(100.0*COUNT(*) FILTER (WHERE r.recommended=TRUE)
                     / NULLIF(COUNT(*),0),2) AS positive_percent,
               ROUND(AVG(r.playtime_forever_minutes/60.0)::numeric,1) AS average_hours
        FROM reviews r JOIN games g ON g.app_id=r.app_id
        WHERE g.app_id = ANY(%s)
        GROUP BY g.app_id,g.name ORDER BY g.name
    """,
    "genres": """
        SELECT g.app_id,g.name,gg.genre
        FROM game_genres gg JOIN games g ON g.app_id=gg.app_id
        WHERE g.app_id = ANY(%s) ORDER BY g.name,gg.genre
    """,
    "platforms": """
        SELECT g.name,p.windows,p.mac,p.linux
        FROM game_platforms p JOIN games g ON g.app_id=p.app_id
        WHERE g.app_id = ANY(%s) ORDER BY g.name
    """,
    "prices": """
        SELECT DISTINCT ON (p.app_id,p.region)
            p.app_id,g.name,p.region,p.currency,p.initial_price,
            p.final_price,p.discount_percent,p.collected_at
        FROM game_price_history p JOIN games g ON g.app_id=p.app_id
        WHERE p.app_id = ANY(%s)
        ORDER BY p.app_id,p.region,p.collected_at DESC,p.id DESC
    """,
}


def report_rows(name: str, ids: list[int]):
    return fetch_all(REPORT_QUERIES[name], (ids,)) if ids else []
