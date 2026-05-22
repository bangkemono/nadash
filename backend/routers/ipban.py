from fastapi import APIRouter, HTTPException, Depends, Header
import asyncpg
from db import get_pool
from schemas import IpBanCreate
from dependencies import verify_admin, verify_admin_optional


router = APIRouter(prefix="/api/ipbans", tags=["ipbans"])


async def _resolve_agent(x_waf_agent_key: str | None = None) -> bool:
    if not x_waf_agent_key:
        return False
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id FROM sites WHERE agent_api_key = $1",
            x_waf_agent_key,
        )
        return row is not None


@router.get("/")
async def list_bans(list_filter: str | None = None, _admin=Depends(verify_admin)):
    pool = get_pool()
    async with pool.acquire() as conn:
        if list_filter:
            rows = await conn.fetch(
                "SELECT id, ip, list, reason, created_by, created_at FROM ip_bans WHERE list = $1 ORDER BY created_at DESC",
                list_filter,
            )
        else:
            rows = await conn.fetch(
                "SELECT id, ip, list, reason, created_by, created_at FROM ip_bans ORDER BY created_at DESC"
            )
        return {"bans": [dict(r, id=str(r["id"]), created_at=r["created_at"].isoformat()) for r in rows]}


@router.post("/")
async def create_ban(
    data: IpBanCreate,
    _admin: dict | None = Depends(verify_admin_optional),
    x_waf_agent_key: str | None = Header(None),
):
    if _admin is None and not await _resolve_agent(x_waf_agent_key):
        raise HTTPException(status_code=401, detail="Admin or agent auth required")
    pool = get_pool()
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                "INSERT INTO ip_bans (ip, list, reason, created_by) VALUES ($1, $2, $3, $4) RETURNING id, ip, list, reason, created_at",
                data.ip, data.list, data.reason, "agent" if _admin is None else _admin.get("username", "admin"),
            )
            return {"status": "ok", "ban": dict(row, id=str(row["id"]), created_at=row["created_at"].isoformat())}
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="IP already has a ban/whitelist entry")


@router.delete("/{ban_id}")
async def delete_ban(ban_id: str, _admin=Depends(verify_admin)):
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute("DELETE FROM ip_bans WHERE id = $1", ban_id)
        if result == "DELETE 0":
            raise HTTPException(status_code=404, detail="Ban not found")
        return {"status": "ok"}


@router.patch("/{ban_id}")
async def update_ban(ban_id: str, data: IpBanCreate, _admin=Depends(verify_admin)):
    pool = get_pool()
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                "UPDATE ip_bans SET ip = $1, list = $2, reason = $3 WHERE id = $4 RETURNING id, ip, list, reason, created_at",
                data.ip, data.list, data.reason, ban_id,
            )
            if not row:
                raise HTTPException(status_code=404, detail="Ban not found")
            return {"status": "ok", "ban": dict(row, id=str(row["id"]), created_at=row["created_at"].isoformat())}
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="IP already has a ban/whitelist entry")


@router.get("/check")
async def check_ip(x_waf_agent_key: str = Header(...), src_ip: str = ""):
    """Agent endpoint: check if an IP is blacklisted or whitelisted."""
    if not await _resolve_agent(x_waf_agent_key):
        raise HTTPException(status_code=401, detail="Invalid agent key")
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT list, reason FROM ip_bans WHERE ip = $1",
            src_ip,
        )
        if not row:
            return {"list": "none", "reason": None}
        return {"list": row["list"], "reason": row["reason"]}


@router.post("/sync", include_in_schema=False)
async def sync_bans(x_waf_agent_key: str = Header(...)):
    """Agent endpoint: fetch all active bans for iptables sync."""
    if not await _resolve_agent(x_waf_agent_key):
        raise HTTPException(status_code=401, detail="Invalid agent key")
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT ip, list, reason FROM ip_bans")
        return {"bans": [dict(r) for r in rows]}


flagged_router = APIRouter(prefix="/api/flagged", tags=["flagged"], dependencies=[Depends(verify_admin)])


@flagged_router.get("/")
async def list_flagged():
    """Show IPs that triggered blocks recently, for admin review."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT src_ip,
                   COUNT(*) as total,
                   MAX(score) as max_score,
                   MAX(time) as last_seen,
                   COUNT(*) FILTER (WHERE rate_limited) as rate_limited_count,
                   COUNT(*) FILTER (WHERE user_agent LIKE '%bot%' OR user_agent LIKE '%crawl%') as bot_count
            FROM waf_logs
            WHERE action = 'block'
              AND time > NOW() - INTERVAL '24 hours'
            GROUP BY src_ip
            ORDER BY total DESC
            LIMIT 100
        """)
        existing_bans = await conn.fetch("SELECT ip, list FROM ip_bans")
        banned = {r["ip"]: r["list"] for r in existing_bans}
        flagged = []
        for r in rows:
            ip = r["src_ip"]
            flagged.append({
                "ip": ip,
                "total": r["total"],
                "max_score": r["max_score"],
                "last_seen": r["last_seen"].isoformat() if hasattr(r["last_seen"], "isoformat") else str(r["last_seen"]),
                "rate_limited": r["rate_limited_count"],
                "bot": r["bot_count"],
                "status": banned.get(ip, "none"),
            })
        return {"flagged": flagged}
