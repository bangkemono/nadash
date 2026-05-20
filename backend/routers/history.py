from typing import Optional
from fastapi import APIRouter, Depends
from db import get_pool
from dependencies import verify_admin
from query_utils import build_conditions, build_where

router = APIRouter(prefix="/api", tags=["history"], dependencies=[Depends(verify_admin)])


@router.get("/history")
async def get_history(
    page: int = 1,
    limit: int = 50,
    start: Optional[str] = None,
    end: Optional[str] = None,
    action: Optional[str] = None,
):
    pool = get_pool()
    conditions, args = build_conditions(start, end, action)
    where = build_where(conditions)
    offset = (page - 1) * limit
    limit_idx = len(args) + 1
    offset_idx = limit_idx + 1

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""SELECT w.time, w.src_ip, w.method, w.uri, w.score, w.action, w.location, s.name as site_name
                FROM waf_logs w JOIN sites s ON w.site_id = s.id
                {where}
                ORDER BY w.time DESC LIMIT ${limit_idx} OFFSET ${offset_idx}""",
            *args, limit, offset,
        )
        extra = await conn.fetchval(
            f"SELECT COUNT(*) FROM waf_logs {where}", *args,
        )

    return {
        "records": [dict(r) for r in rows],
        "hasMore": (extra or 0) > (page * limit),
    }
