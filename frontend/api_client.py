"""Only HTTP client: frontend does not connect directly to PostgreSQL."""
import os

import pandas as pd
import requests

BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")


class ApiError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        self.status_code = status_code
        super().__init__(message)


def call(method: str, path: str, *, params: dict | None = None, json_body: dict | None = None, timeout: int = 60):
    try:
        res = requests.request(method, BASE_URL + path, params=params, json=json_body, timeout=timeout)
        if not res.ok:
            try:
                message = res.json().get("detail", res.text[:200])
            except ValueError:
                message = res.text[:200]
            raise ApiError(str(message), status_code=res.status_code)
        return res.json()
    except requests.RequestException as exc:
        raise ApiError(f"Cannot contact FastAPI at {BASE_URL}: {exc}") from exc


def list_games():
    return call("GET", "/api/games")["items"]


def search_steam(term: str):
    return call("GET", "/api/steam/search", params={"q": term})["items"]


def add_game(app_id: int):
    return call("POST", f"/api/games/{app_id}", timeout=90)


def refresh_game(app_id: int, kind: str):
    return call("POST", f"/api/games/{app_id}/refresh/{kind}", timeout=150)["data"]


def load_selected(report: str, ids: list[int]):
    if not ids:
        return pd.DataFrame()
    data = call("GET", f"/api/reports/{report}", params={"ids": ",".join(map(str, ids))})
    return pd.DataFrame(data["items"])


def tracked_games():
    return call("GET", "/api/tracking")["items"]


def start_tracking(app_ids: list[int]):
    return call("POST", "/api/tracking", json_body={"app_ids": app_ids})["items"]


def stop_tracking(app_ids: list[int]):
    return call("DELETE", "/api/tracking", json_body={"app_ids": app_ids})["items"]


def favorite_games():
    return call("GET", "/api/collections/favorites")["items"]

def favorite_add(app_ids: list[int]):
    return call("POST", "/api/collections/favorites", json_body={"app_ids": app_ids})["items"]

def favorite_remove(app_ids: list[int]):
    return call("DELETE", "/api/collections/favorites", json_body={"app_ids": app_ids})["items"]

def comparison_games():
    return call("GET", "/api/collections/comparison")["items"]

def comparison_save(app_ids: list[int]):
    return call("PUT", "/api/collections/comparison", json_body={"app_ids": app_ids})["items"]
