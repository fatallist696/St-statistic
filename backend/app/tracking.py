"""Persistent allowlist of Steam games monitored by the scheduled collector."""
from app.db import connection, fetch_all

MAX_TRACKED = 30


def ensure_tracking_table():
    """Safe on existing volumes; Compose initialization SQL is only run once."""
    with connection() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS tracked_games (
                app_id BIGINT PRIMARY KEY REFERENCES games(app_id) ON DELETE CASCADE,
                enabled_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)


def list_tracked():
    ensure_tracking_table()
    return fetch_all("""
        SELECT t.app_id, g.name, t.enabled_at,
               (SELECT MAX(h.collected_at)
                  FROM game_player_history h WHERE h.app_id = t.app_id) AS last_sample
        FROM tracked_games t
        JOIN games g ON g.app_id = t.app_id
        ORDER BY g.name, t.app_id
    """)


def add_tracked(app_ids):
    unique = sorted(set(app_ids))
    if not unique or len(unique) > MAX_TRACKED:
        raise ValueError(f"Choose between 1 and {MAX_TRACKED} games")
    if any(not isinstance(i, int) or isinstance(i, bool) or i < 1 for i in unique):
        raise ValueError("AppIDs must be positive integers")
    ensure_tracking_table()
    with connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT app_id FROM games WHERE app_id = ANY(%s)", (unique,))
        existing = {int(row["app_id"]) for row in cur.fetchall()}
        if existing != set(unique):
            raise ValueError("All tracked games must already exist in the catalog")
        cur.execute("SELECT app_id FROM tracked_games FOR UPDATE")
        current = {int(row["app_id"]) for row in cur.fetchall()}
        if len(current | set(unique)) > MAX_TRACKED:
            raise ValueError(f"Maximum {MAX_TRACKED} tracked games")
        for app_id in unique:
            cur.execute("INSERT INTO tracked_games(app_id) VALUES (%s) ON CONFLICT DO NOTHING", (app_id,))
    return list_tracked()


def remove_tracked(app_ids):
    unique = sorted(set(app_ids))
    ensure_tracking_table()
    with connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM tracked_games WHERE app_id = ANY(%s)", (unique,))
    return list_tracked()
