from enum import Enum

import psycopg
import requests
from fastapi import APIRouter, HTTPException, Query

from app.services.games import add_game, list_games
from app.services.updates import refresh

router = APIRouter(prefix="/api/games", tags=["Games"])


class UpdateKind(str, Enum):
    details = "details"
    online = "online"
    reviews = "reviews"
    prices = "prices"
    all = "all"


def run_action(action):
    try:
        return action()
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else 502
        raise HTTPException(status_code=429 if status == 429 else 502,
                            detail="Steam rate limit reached" if status == 429 else "Steam API request failed") from exc
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Steam API is unavailable") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except psycopg.Error as exc:
        raise HTTPException(status_code=503, detail="Database operation failed") from exc


@router.get("")
def games(search: str = "", limit: int = Query(5000, ge=1, le=5000)):
    return {"items": list_games(search, limit)}


@router.post("/{app_id}", status_code=201)
def create_game(app_id: int):
    if app_id < 1:
        raise HTTPException(422, detail="AppID must be positive")
    return run_action(lambda: add_game(app_id))


@router.post("/{app_id}/refresh/{kind}")
def update_game(app_id: int, kind: UpdateKind):
    if app_id < 1:
        raise HTTPException(422, detail="AppID must be positive")
    return {"app_id": app_id, "kind": kind.value, "data": run_action(lambda: refresh(app_id, kind.value))}
