"""Persist a single-user favorites library and active comparison in PostgreSQL.

The large imported Steam catalog is NOT the favorites list. Favorites are explicit
user choices; comparing games and collecting snapshots are independent choices.
"""
from app.db import connection

MAX_COMPARE = 10
MAX_FAVORITES = 500
KINDS = {"favorites", "comparison"}


def ensure_table():
    """Upgrade existing PostgreSQL volumes without rebuilding or dropping tables."""
    with connection() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS saved_game_lists (
                list_name VARCHAR(16) NOT NULL CHECK (list_name IN ('favorites', 'comparison')),
                app_id BIGINT NOT NULL REFERENCES games(app_id) ON DELETE CASCADE,
                added_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                PRIMARY KEY (list_name, app_id)
            )
        """)


def _check_kind(kind):
    if kind not in KINDS:
        raise ValueError("Unknown list")


def _check_ids(ids, max_count):
    if not isinstance(ids, list) or len(ids) > max_count:
        raise ValueError(f"Expected a list with up to {max_count} AppIDs")
    if any(type(x) is not int or x <= 0 for x in ids):
        raise ValueError("AppIDs must be positive integers")
    if len(ids) != len(set(ids)):
        raise ValueError("AppIDs must be unique")


def list_saved(kind):
    _check_kind(kind)
    ensure_table()
    with connection() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT l.app_id, g.name, l.added_at
            FROM saved_game_lists l JOIN games g ON g.app_id = l.app_id
            WHERE l.list_name = %s
            ORDER BY l.added_at, g.name, l.app_id
        """, (kind,))
        return cur.fetchall()


def _ensure_games_exist(cur, ids):
    if not ids:
        return
    cur.execute("SELECT app_id FROM games WHERE app_id = ANY(%s)", (ids,))
    found = {int(row['app_id']) for row in cur.fetchall()}
    if found != set(ids):
        raise ValueError("Some AppIDs are missing from the Steam catalog")


def add_favorites(ids):
    _check_ids(ids, MAX_FAVORITES)
    ensure_table()
    with connection() as conn, conn.cursor() as cur:
        _ensure_games_exist(cur, ids)
        # Advisory transaction lock: two simultaneous requests cannot break the limit.
        cur.execute("SELECT pg_advisory_xact_lock(84563721)")
        cur.execute("SELECT app_id FROM saved_game_lists WHERE list_name='favorites'")
        current = {int(row['app_id']) for row in cur.fetchall()}
        if len(current | set(ids)) > MAX_FAVORITES:
            raise ValueError(f"No more than {MAX_FAVORITES} favorite games")
        for app_id in ids:
            cur.execute("""
                INSERT INTO saved_game_lists(list_name, app_id)
                VALUES ('favorites', %s) ON CONFLICT DO NOTHING
            """, (app_id,))
    return list_saved('favorites')


def remove_favorites(ids):
    _check_ids(ids, MAX_FAVORITES)
    ensure_table()
    with connection() as conn, conn.cursor() as cur:
        cur.execute("""
            DELETE FROM saved_game_lists
            WHERE list_name='favorites' AND app_id=ANY(%s)
        """, (ids,))
    # Never delete catalog rows, game history or active comparison here.
    return list_saved('favorites')


def save_comparison(ids):
    _check_ids(ids, MAX_COMPARE)
    ensure_table()
    with connection() as conn, conn.cursor() as cur:
        _ensure_games_exist(cur, ids)
        cur.execute("SELECT pg_advisory_xact_lock(84563722)")
        # Preserve existing timestamps for unchanged comparison selections.
        cur.execute("""
            DELETE FROM saved_game_lists
            WHERE list_name='comparison' AND NOT (app_id=ANY(%s))
        """, (ids,))
        for app_id in ids:
            cur.execute("""
                INSERT INTO saved_game_lists(list_name, app_id)
                VALUES ('comparison', %s) ON CONFLICT DO NOTHING
            """, (app_id,))
    return list_saved('comparison')
