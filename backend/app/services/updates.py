"""Persist Steam API snapshots. Each update is an independent transaction."""
from datetime import datetime, timezone
from decimal import Decimal
import time

from app.db import connection, fetch_all
from app.steam_client import REGIONS, steam


def parse_date(value):
    if not value:
        return None
    for fmt in ("%d %b, %Y", "%d %b %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def parse_timestamp(value):
    return datetime.fromtimestamp(int(value), tz=timezone.utc) if value is not None else None


def ensure_game(app_id):
    if not fetch_all("SELECT 1 FROM games WHERE app_id=%s", (app_id,)):
        raise ValueError("This game is not in the database. Add it first.")


def update_details(app_id: int, data: dict | None = None):
    ensure_game(app_id)
    data = data if data is not None else steam.game_details(app_id)
    if not data:
        raise ValueError("Game details unavailable")
    release = data.get("release_date") or {}
    meta = data.get("metacritic") or {}
    platforms = data.get("platforms") or {}
    try:
        age = int(data.get("required_age"))
    except (ValueError, TypeError):
        age = None
    release_date = None if release.get("coming_soon") else parse_date(release.get("date"))
    developers = data.get("developers") or []
    publishers = data.get("publishers") or []
    with connection() as conn, conn.cursor() as cur:
        cur.execute("""
            UPDATE games SET
              name=COALESCE(%s,name), app_type=%s, release_date=%s,
              is_free=%s, required_age=%s, metacritic_score=%s,
              developer=COALESCE(%s,developer),
              publisher=COALESCE(%s,publisher), updated_at=NOW()
            WHERE app_id=%s
        """, (data.get("name"), data.get("type"), release_date,
              data.get("is_free"), age, meta.get("score"),
              ", ".join(developers) if developers else None,
              ", ".join(publishers) if publishers else None, app_id))
        cur.execute("""
            INSERT INTO game_platforms (app_id, windows, mac, linux)
            VALUES (%s,%s,%s,%s)
            ON CONFLICT (app_id) DO UPDATE SET
            windows=EXCLUDED.windows, mac=EXCLUDED.mac, linux=EXCLUDED.linux
        """, (app_id, platforms.get("windows"), platforms.get("mac"), platforms.get("linux")))
        cur.execute("DELETE FROM game_genres WHERE app_id=%s", (app_id,))
        for genre in data.get("genres") or []:
            name = genre.get("description")
            if name:
                cur.execute("INSERT INTO game_genres (app_id, genre) VALUES (%s,%s) "
                            "ON CONFLICT DO NOTHING", (app_id, name))
    return {"result": "updated"}


def update_online(app_id: int):
    ensure_game(app_id)
    count = steam.online(app_id)
    with connection() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO game_player_history "
                    "(app_id,player_count,collected_at) VALUES (%s,%s,%s)",
                    (app_id, count, datetime.now(timezone.utc)))
    return {"player_count": count}


def update_reviews(app_id: int):
    ensure_game(app_id)
    reviews = steam.reviews(app_id)
    with connection() as conn, conn.cursor() as cur:
        for review in reviews:
            review_id = review.get("recommendationid")
            if review_id is None:
                continue
            author = review.get("author") or {}
            weighted = review.get("weighted_vote_score")
            weighted = Decimal(str(weighted)) if weighted is not None else None
            cur.execute("""
                INSERT INTO reviews (
                    review_id, app_id, language, review_text, recommended,
                    created_at, updated_at, playtime_forever_minutes,
                    playtime_at_review_minutes, helpful_votes, funny_votes,
                    weighted_vote_score
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (review_id) DO UPDATE SET
                    review_text=EXCLUDED.review_text,
                    recommended=EXCLUDED.recommended,
                    updated_at=EXCLUDED.updated_at,
                    playtime_forever_minutes=EXCLUDED.playtime_forever_minutes,
                    helpful_votes=EXCLUDED.helpful_votes,
                    funny_votes=EXCLUDED.funny_votes,
                    weighted_vote_score=EXCLUDED.weighted_vote_score
            """, (
                int(review_id), app_id, review.get("language"), review.get("review"),
                review.get("voted_up"), parse_timestamp(review.get("timestamp_created")),
                parse_timestamp(review.get("timestamp_updated")),
                author.get("playtime_forever"), author.get("playtime_at_review"),
                review.get("votes_up"), review.get("votes_funny"), weighted,
            ))
    return {"reviews_received": len(reviews)}


def update_prices(app_id: int):
    ensure_game(app_id)
    saved = 0
    for region in REGIONS:
        data = steam.game_details(app_id, region=region)
        price = data.get("price_overview") if data else None
        if price:
            with connection() as conn, conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO game_price_history (
                        app_id,region,currency,initial_price,final_price,
                        discount_percent,collected_at
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s)
                """, (app_id, region, price.get("currency"), price.get("initial"),
                      price.get("final"), price.get("discount_percent"),
                      datetime.now(timezone.utc)))
            saved += 1
        if region != list(REGIONS)[-1]:
            time.sleep(0.5)
    return {"prices_saved": saved}


UPDATERS = {
    "details": update_details,
    "online": update_online,
    "reviews": update_reviews,
    "prices": update_prices,
}


def refresh(app_id: int, kind: str) -> dict:
    if kind == "all":
        return {name: fn(app_id) for name, fn in UPDATERS.items()}
    return UPDATERS[kind](app_id)
