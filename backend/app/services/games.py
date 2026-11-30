"""Catalog listing and new game insertion."""

from app.db import connection, fetch_all
from app.steam_client import steam


def list_games(query: str = "", limit: int = 5000) -> list[dict]:
    if query:
        return fetch_all(
            "SELECT app_id, name FROM games WHERE name ILIKE %s "
            "ORDER BY name, app_id LIMIT %s",
            (f"%{query}%", limit),
        )
    return fetch_all("SELECT app_id, name FROM games ORDER BY name, app_id LIMIT %s", (limit,))


def add_game(app_id: int) -> dict:
    data = steam.game_details(app_id)
    if not data or not data.get("name"):
        raise ValueError("Steam did not return game details for this AppID")
    if data.get("type") != "game":
        raise ValueError("This AppID is not classified as a game")
    with connection() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO games (app_id, name) VALUES (%s, %s) "
            "ON CONFLICT (app_id) DO UPDATE SET name = EXCLUDED.name",
            (app_id, data["name"]),
        )
    from app.services.updates import update_details
    # Accept already-fetched data: do not make the same Steam request twice.
    update_details(app_id, data=data)
    return {"app_id": app_id, "name": data["name"]}
