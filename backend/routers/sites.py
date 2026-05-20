import os
from fastapi import APIRouter, HTTPException, status, Depends, Header
import asyncpg
from schemas import SiteCreate
from db import get_pool
from config import WAF_BOOTSTRAP_KEY
from dependencies import verify_admin, verify_admin_optional

router = APIRouter(prefix="/api/sites", tags=["sites"])


@router.get("/")
async def list_sites(_admin=Depends(verify_admin)):
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, name, target_ip, upstream_url, agent_api_key, created_at FROM sites ORDER BY created_at DESC"
        )
        return {"sites": [dict(r) for r in rows]}


@router.post("/")
async def create_site(
    data: SiteCreate,
    x_waf_bootstrap_key: str | None = Header(None),
    _admin: dict | None = Depends(verify_admin_optional),
):
    """
    Agent auto-registration or admin-created site.
    Accepts either a matching WAF_BOOTSTRAP_KEY header (for agent self-registration)
    or a valid admin JWT (for manual site creation via dashboard).
    """
    if not _is_bootstrap_authorized(x_waf_bootstrap_key) and _admin is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid bootstrap key or admin auth required",
        )

    token = f"sk_live_{os.urandom(12).hex()}"
    pool = get_pool()
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                "INSERT INTO sites (name, target_ip, upstream_url, agent_api_key) VALUES ($1, $2, $3, $4) RETURNING id, upstream_url",
                data.name,
                data.target_ip,
                data.upstream_url,
                token,
            )
            return {"status": "ok", "id": str(row["id"]), "key": token, "upstream_url": row["upstream_url"]}
        except asyncpg.UniqueViolationError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A site with this name or key already exists",
            )


def _is_bootstrap_authorized(bootstrap_key: str | None) -> bool:
    if WAF_BOOTSTRAP_KEY and bootstrap_key == WAF_BOOTSTRAP_KEY:
        return True
    return False


@router.get("/config")
async def agent_config(x_waf_agent_key: str = Header(...)):
    """Return site config for an agent given its API key."""
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, name, target_ip, upstream_url, agent_api_key FROM sites WHERE agent_api_key = $1",
            x_waf_agent_key,
        )
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Site not found")
        return {"id": str(row["id"]), "name": row["name"], "target_ip": row["target_ip"], "upstream_url": row["upstream_url"], "agent_api_key": row["agent_api_key"]}


@router.delete("/{site_id}")
async def delete_site(site_id: str, _admin=Depends(verify_admin)):
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute("DELETE FROM sites WHERE id = $1", site_id)
        if result == "DELETE 0":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Site not found")
        return {"status": "ok"}
