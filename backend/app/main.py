"""FastAPI entrypoint. Browse interactive API docs at /docs."""
from fastapi import FastAPI, HTTPException

from app.db import check_database
from app.routes import games, reports, steam, tracking, collections

app = FastAPI(title="Steam Analytics API", version="1.0.0")
app.include_router(games.router)
app.include_router(reports.router)
app.include_router(steam.router)
app.include_router(tracking.router)
app.include_router(collections.router)


@app.get("/health", tags=["Health"])
def health():
    try:
        check_database()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok", "database": "connected"}
