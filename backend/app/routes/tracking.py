"""API for configuring which games receive automatic online snapshots."""
from fastapi import APIRouter, HTTPException
import psycopg

from app.tracking import add_tracked, list_tracked, remove_tracked

router = APIRouter(prefix="/api/tracking", tags=["Automatic collection"])


def parse_app_ids(payload: dict):
    ids = payload.get("app_ids")
    if not isinstance(ids, list) or not ids:
        raise HTTPException(status_code=422, detail="Provide a non-empty app_ids list")
    if any(not isinstance(value, int) or isinstance(value, bool) for value in ids):
        raise HTTPException(status_code=422, detail="AppIDs must be integers")
    return ids


@router.get("")
def get_tracked():
    return {"items": list_tracked()}


@router.post("")
def track_games(payload: dict):
    try:
        return {"items": add_tracked(parse_app_ids(payload))}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except psycopg.Error as exc:
        raise HTTPException(status_code=503, detail="Database operation failed") from exc


@router.delete("")
def untrack_games(payload: dict):
    try:
        return {"items": remove_tracked(parse_app_ids(payload))}
    except psycopg.Error as exc:
        raise HTTPException(status_code=503, detail="Database operation failed") from exc
