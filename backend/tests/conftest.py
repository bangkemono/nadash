from __future__ import annotations

import asyncio
import os
from typing import AsyncGenerator
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("WAF_BOOTSTRAP_KEY", "test-bootstrap-key")

from config import CORS_ORIGINS
from db import init_pool, close_pool, get_pool
from routers import sites, ingest, dashboard, history, export, modules


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="module")
async def db_pool():
    await init_pool()
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute("TRUNCATE admins, sites, waf_logs, history CASCADE")
    yield pool
    await close_pool()


@pytest_asyncio.fixture
async def app(db_pool) -> AsyncGenerator[FastAPI, None]:
    app = FastAPI(title="WAF Backend Test")
    app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

    mock_ml = AsyncMock()
    mock_ml.predict_async = AsyncMock(return_value=("allow", 0.0))
    app.state.ml = mock_ml

    app.include_router(sites.router)
    app.include_router(ingest.router)
    app.include_router(dashboard.router)
    app.include_router(history.router)
    app.include_router(export.router)
    app.include_router(modules.router)

    @app.get("/api/health")
    async def health():
        return {"status": "ok"}

    yield app


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def agent_key(client: AsyncClient) -> str:
    from config import WAF_BOOTSTRAP_KEY

    res = await client.post(
        "/api/sites/",
        json={"name": "test-agent", "target_ip": "10.0.0.1"},
        headers={"X-WAF-Bootstrap-Key": WAF_BOOTSTRAP_KEY},
    )
    assert res.status_code == 200
    return res.json()["key"]
