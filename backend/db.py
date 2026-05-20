import asyncio
import logging
import asyncpg
from config import DATABASE_URL, DB_POOL_MIN, DB_POOL_MAX

logger = logging.getLogger(__name__)

_pool: asyncpg.Pool | None = None

async def init_pool():
    global _pool
    for attempt in range(10):
        try:
            _pool = await asyncpg.create_pool(
                dsn=DATABASE_URL,
                min_size=DB_POOL_MIN,
                max_size=DB_POOL_MAX,
            )
            logger.info("Database pool initialized (min=%d, max=%d)", DB_POOL_MIN, DB_POOL_MAX)
            return
        except Exception as e:
            logger.warning("DB connect attempt %d/10 failed: %s", attempt + 1, e)
            await asyncio.sleep(3)
    logger.critical("Failed to create database pool after 10 attempts")
    raise RuntimeError("Could not connect to database after 10 attempts")

async def close_pool():
    global _pool
    if _pool:
        await _pool.close()
        logger.info("Database pool closed")

def get_pool() -> asyncpg.Pool:
    assert _pool is not None, "Database pool not initialized"
    return _pool
