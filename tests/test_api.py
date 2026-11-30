"""FastAPI smoke tests, without a running database or external Steam calls."""
import importlib.util
import sys
import types
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / 'backend'
sys.path.insert(0, str(BACKEND))

# The developer test environment may not have psycopg; production Docker image does.
if importlib.util.find_spec('psycopg') is None:
    psycopg_stub = types.ModuleType('psycopg')
    psycopg_stub.Error = type('DatabaseError', (Exception,), {})
    rows_stub = types.ModuleType('psycopg.rows')
    rows_stub.dict_row = object()
    sys.modules['psycopg'] = psycopg_stub
    sys.modules['psycopg.rows'] = rows_stub

from fastapi.testclient import TestClient
from app.main import app
import app.routes.reports as reports_route
import app.routes.games as games_route
import app.routes.steam as steam_route

client = TestClient(app)


def test_swagger_docs():
    assert client.get('/docs').status_code == 200
    schema = client.get('/openapi.json').json()
    assert '/api/games/{app_id}/refresh/{kind}' in schema['paths']


def test_unknown_report_is_404():
    assert client.get('/api/reports/not_a_report').status_code == 404


def test_invalid_report_ids_are_rejected():
    assert client.get('/api/reports/overview?ids=abc').status_code == 422
    assert client.get('/api/reports/overview?ids=-5').status_code == 422
    assert client.get('/api/reports/overview?ids=' + ','.join(map(str, range(1, 12)))).status_code == 422


def test_report_can_return_records(monkeypatch):
    monkeypatch.setattr(reports_route, 'report_rows',
                        lambda name, ids: [{'app_id': ids[0], 'name': 'Dota 2'}])
    r = client.get('/api/reports/overview?ids=570')
    assert r.status_code == 200
    assert r.json()['items'][0]['app_id'] == 570


def test_games_list_no_db(monkeypatch):
    monkeypatch.setattr(games_route, 'list_games',
                        lambda query, limit: [{'app_id': 730, 'name': 'Counter-Strike 2'}])
    response = client.get('/api/games')
    assert response.status_code == 200
    assert response.json()['items'][0]['app_id'] == 730


def test_search_only_via_backend(monkeypatch):
    monkeypatch.setattr(steam_route.steam, 'search_games',
                        lambda q: [{'id': 570, 'name': 'Dota 2'}])
    r = client.get('/api/steam/search?q=dota')
    assert r.status_code == 200
    assert r.json()['items'][0]['id'] == 570


def test_post_rejects_bad_app_id():
    assert client.post('/api/games/0').status_code == 422
    assert client.post('/api/games/-10/refresh/online').status_code == 422
    assert client.post('/api/games/570/refresh/unsupported').status_code == 422


def test_add_game_calls_service(monkeypatch):
    monkeypatch.setattr(games_route, 'add_game',
                        lambda app_id: {'app_id': app_id, 'name': 'Dota 2'})
    response = client.post('/api/games/570')
    assert response.status_code == 201
    assert response.json() == {'app_id': 570, 'name': 'Dota 2'}


def test_refresh_service_value_error_is_http_400(monkeypatch):
    def fail(app_id, kind):
        raise ValueError('This game is not in the database. Add it first.')

    monkeypatch.setattr(games_route, 'refresh', fail)
    response = client.post('/api/games/999999/refresh/online')
    assert response.status_code == 400
    assert 'not in the database' in response.json()['detail']


def test_report_empty_selection_has_empty_items(monkeypatch):
    monkeypatch.setattr(reports_route, 'report_rows',
                        lambda name, ids: [])
    response = client.get('/api/reports/overview')
    assert response.status_code == 200
    assert response.json() == {'items': []}


# Persistent favorites and comparison must remain independent of the auto collector.
import app.routes.collections as collections_route


def test_collection_routes_registered():
    paths = client.get('/openapi.json').json()['paths']
    assert '/api/collections/favorites' in paths
    assert '/api/collections/comparison' in paths


def test_favorites_list(monkeypatch):
    monkeypatch.setattr(collections_route, 'list_saved', lambda kind: [{'app_id': 570, 'name': 'Dota 2'}])
    response = client.get('/api/collections/favorites')
    assert response.status_code == 200
    assert response.json()['items'][0]['app_id'] == 570


def test_save_comparison(monkeypatch):
    monkeypatch.setattr(collections_route, 'save_comparison', lambda ids: [{'app_id': x} for x in ids])
    response = client.put('/api/collections/comparison', json={'app_ids': [730, 570]})
    assert response.status_code == 200
    assert [x['app_id'] for x in response.json()['items']] == [730, 570]


def test_invalid_list_payload():
    assert client.put('/api/collections/comparison', json={'wrong': [570]}).status_code == 422
