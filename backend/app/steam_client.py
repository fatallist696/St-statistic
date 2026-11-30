"""All outgoing Steam requests live here (not in Streamlit)."""
import json
import threading

import requests

STORE_API = "https://store.steampowered.com/api/appdetails"
SEARCH_API = "https://store.steampowered.com/api/storesearch/"
ONLINE_API = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
REVIEWS_API = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"
REGIONS = {"us": "United States", "de": "Germany", "jp": "Japan"}


class SteamClient:
    def __init__(self):
        self._local = threading.local()

    def _session(self) -> requests.Session:
        # A requests.Session is not shared between FastAPI worker threads.
        if not hasattr(self._local, "session"):
            session = requests.Session()
            session.headers.update({"User-Agent": "SteamAnalytics/1.0", "Accept": "application/json"})
            self._local.session = session
        return self._local.session

    def request_json(self, url: str, params: dict) -> dict:
        response = self._session().get(url, params=params, timeout=30)
        response.raise_for_status()
        if "json" not in response.headers.get("Content-Type", "").lower():
            raise ValueError("Steam returned a non-JSON response")
        return response.json()

    def game_details(self, app_id: int, region: str = "us") -> dict | None:
        data = self.request_json(STORE_API, {"appids": app_id, "cc": region, "l": "english"})
        entry = data.get(str(app_id)) or {}
        return entry.get("data") if entry.get("success") else None

    def search_games(self, term: str) -> list[dict]:
        data = self.request_json(SEARCH_API, {"term": term, "l": "english", "cc": "us"})
        return data.get("items") or []

    def online(self, app_id: int) -> int:
        data = self.request_json(ONLINE_API, {"appid": app_id}).get("response") or {}
        count = data.get("player_count")
        if data.get("result") != 1 or not isinstance(count, int) or count < 0:
            raise ValueError("Steam online data unavailable")
        return count

    def reviews(self, app_id: int) -> list[dict]:
        params = {
            "appid": app_id, "filter": 1, "languages": ["all"],
            "review_type": 0, "purchase_type": 1,
            "num_per_page": 100, "cursor": "*",
        }
        data = self.request_json(REVIEWS_API, {"input_json": json.dumps(params)})
        return (data.get("response") or {}).get("reviews") or []


steam = SteamClient()
