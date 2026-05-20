from fastapi import Header, HTTPException, Request, status
from db import get_pool
from auth import verify_token

async def verify_agent(x_waf_agent_key: str | None = Header(None)) -> dict:
    if not x_waf_agent_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing agent key")
    pool = get_pool()
    async with pool.acquire() as conn:
        site = await conn.fetchrow(
            "SELECT id, name FROM sites WHERE agent_api_key = $1",
            x_waf_agent_key,
        )
        if not site:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid agent key")
        return dict(site)


async def verify_admin(request: Request):
    token = _extract_token(request)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return payload


async def verify_admin_optional(request: Request) -> dict | None:
    token = _extract_token(request)
    if not token:
        return None
    return verify_token(token)


def _extract_token(request: Request) -> str | None:
    token = request.cookies.get("auth_token")
    if token:
        return token
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:]
    return None
