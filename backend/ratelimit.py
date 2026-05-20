import asyncpg

_WINDOW_SECONDS = 60
_MAX_REQUESTS = 100


async def check_rate_limit(conn: asyncpg.Connection, src_ip: str) -> tuple[bool, int]:
    row = await conn.fetchrow(
        f"SELECT COUNT(*) AS cnt FROM waf_logs "
        f"WHERE src_ip = $1 AND time > NOW() - INTERVAL '{_WINDOW_SECONDS} seconds'",
        src_ip,
    )
    count = row["cnt"] if row else 0
    if count >= _MAX_REQUESTS:
        return True, count
    return False, count
