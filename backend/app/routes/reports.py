from fastapi import APIRouter, HTTPException, Query
from fastapi.encoders import jsonable_encoder

from app.reports import REPORT_QUERIES, report_rows

router = APIRouter(prefix="/api/reports", tags=["Analytics"])


@router.get("/{report_name}")
def analytics_report(report_name: str, ids: str = Query("", description="Comma-separated Steam AppIDs (max 10)")):
    if report_name not in REPORT_QUERIES:
        raise HTTPException(status_code=404, detail="Unknown report")
    try:
        game_ids = [int(x) for x in ids.split(",") if x.strip()]
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="IDs must be integers") from exc
    if len(game_ids) > 10 or any(app_id <= 0 for app_id in game_ids):
        raise HTTPException(status_code=422, detail="Select 1–10 positive AppIDs")
    # Serialize datetime / Decimal values before returning JSON.
    return {"items": jsonable_encoder(report_rows(report_name, game_ids))}
