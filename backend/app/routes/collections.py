"""REST API for a persistent list of favorites and selected comparison games."""
from fastapi import APIRouter, HTTPException
import psycopg

from app.collections import add_favorites, list_saved, remove_favorites, save_comparison

router = APIRouter(prefix='/api/collections', tags=['Saved games'])


def parse_ids(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get('app_ids'), list):
        raise HTTPException(status_code=422, detail='Expected {"app_ids": [...]}')
    return payload['app_ids']


def execute(fn):
    try:
        return {'items': fn()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except psycopg.Error as exc:
        raise HTTPException(status_code=503, detail='Database operation failed') from exc


@router.get('/favorites')
def get_favorites():
    return execute(lambda: list_saved('favorites'))


@router.post('/favorites')
def add_to_favorites(payload: dict):
    return execute(lambda: add_favorites(parse_ids(payload)))


@router.delete('/favorites')
def remove_from_favorites(payload: dict):
    return execute(lambda: remove_favorites(parse_ids(payload)))


@router.get('/comparison')
def get_comparison():
    return execute(lambda: list_saved('comparison'))


@router.put('/comparison')
def set_comparison(payload: dict):
    return execute(lambda: save_comparison(parse_ids(payload)))
