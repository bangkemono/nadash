import csv
import io
import time
from typing import Optional
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from db import get_pool
from dependencies import verify_admin
from query_utils import build_conditions

router = APIRouter(prefix="/api", tags=["export"], dependencies=[Depends(verify_admin)])


@router.get("/export")
async def export_csv(
    start: Optional[str] = None,
    end: Optional[str] = None,
    action: Optional[str] = None,
):
    pool = get_pool()
    conditions, args = build_conditions(start, end, action)
    query = """SELECT w.time, w.src_ip, w.method, w.uri, w.score, w.action, w.location, s.name as site_name
               FROM waf_logs w JOIN sites s ON w.site_id = s.id"""
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY w.time DESC"

    async with pool.acquire() as conn:
        cursor = await conn.cursor(query, *args)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Time", "Site", "Source IP", "Location", "Method", "URI", "Score", "Action"])

        while True:
            rows = await cursor.fetch(100)
            if not rows:
                break
            for row in rows:
                writer.writerow([
                    row["time"].isoformat() if hasattr(row["time"], "isoformat") else row["time"],
                    row["site_name"] or "",
                    row["src_ip"], row["location"] or "", row["method"], row["uri"], row["score"], row["action"],
                ])

        output.seek(0)
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode("utf-8")),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=waf_export_{int(time.time())}.csv"},
        )


@router.get("/export/json")
async def export_json(
    start: Optional[str] = None,
    end: Optional[str] = None,
    action: Optional[str] = None,
):
    pool = get_pool()
    conditions, args = build_conditions(start, end, action)
    query = """SELECT w.time, w.src_ip, w.method, w.uri, w.score, w.action, w.location, s.name as site_name
               FROM waf_logs w JOIN sites s ON w.site_id = s.id"""
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY w.time DESC"

    async with pool.acquire() as conn:
        rows = await conn.fetch(query, *args)

    return [dict(r) for r in rows]
