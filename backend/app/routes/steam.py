from fastapi import APIRouter, Query

from app.routes.games import run_action
from app.steam_client import steam

router = APIRouter(prefix="/api/steam", tags=["Steam"])


@router.get("/search")
def steam_search(q: str = Query(min_length=2, max_length=120)):
    return {"items": run_action(lambda: steam.search_games(q.strip()))}
