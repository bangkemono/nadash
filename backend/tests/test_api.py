from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import AsyncClient

from db import get_pool
from rules import evaluate as rules_evaluate
from bot_detect import is_known_bot, classify_user_agent


class TestHealth:
    async def test_health(self, client: AsyncClient):
        res = await client.get("/api/health")
        assert res.status_code == 200
        assert res.json() == {"status": "ok"}


class TestAgentAuth:
    async def test_missing_key(self, client: AsyncClient):
        res = await client.post(
            "/api/v1/agent/ingest",
            json={"src_ip": "1.2.3.4", "method": "GET", "uri": "/"},
        )
        assert res.status_code == 401

    async def test_invalid_key(self, client: AsyncClient):
        res = await client.post(
            "/api/v1/agent/ingest",
            json={"src_ip": "1.2.3.4", "method": "GET", "uri": "/"},
            headers={"X-WAF-Agent-Key": "sk_live_badkey"},
        )
        assert res.status_code == 401

    async def test_valid_key(self, client: AsyncClient, agent_key: str):
        res = await client.post(
            "/api/v1/agent/ingest",
            json={"src_ip": "1.2.3.4", "method": "GET", "uri": "/"},
            headers={"X-WAF-Agent-Key": agent_key},
        )
        assert res.status_code == 200


class TestAdminAuth:
    async def test_no_auth(self, client: AsyncClient):
        res = await client.get("/api/dashboard")
        assert res.status_code == 401

    async def test_invalid_token(self, client: AsyncClient):
        res = await client.get("/api/dashboard", cookies={"auth_token": "badtoken"})
        assert res.status_code == 401

    async def test_valid_token(self, client: AsyncClient):
        from auth import JWT_SECRET, JWT_ALGORITHM
        import jwt as pyjwt

        token = pyjwt.encode({"sub": "test", "role": "admin"}, JWT_SECRET, algorithm=JWT_ALGORITHM)
        res = await client.get("/api/dashboard", cookies={"auth_token": token})
        assert res.status_code == 200


class TestSites:
    async def test_create_site_no_bootstrap_key(self, client: AsyncClient):
        res = await client.post(
            "/api/sites/",
            json={"name": "unauth-agent", "target_ip": "10.0.0.99"},
        )
        assert res.status_code == 401

    async def test_create_site_with_bootstrap_key(self, client: AsyncClient):
        from config import WAF_BOOTSTRAP_KEY

        res = await client.post(
            "/api/sites/",
            json={"name": "new-agent", "target_ip": "10.0.0.99"},
            headers={"X-WAF-Bootstrap-Key": WAF_BOOTSTRAP_KEY},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert data["key"].startswith("sk_live_")

    async def test_list_sites_requires_admin(self, client: AsyncClient):
        res = await client.get("/api/sites/")
        assert res.status_code == 401

    async def test_list_sites_as_admin(self, client: AsyncClient, agent_key: str):
        from auth import JWT_SECRET, JWT_ALGORITHM
        import jwt as pyjwt

        token = pyjwt.encode({"sub": "admin", "role": "admin"}, JWT_SECRET, algorithm=JWT_ALGORITHM)
        res = await client.get("/api/sites/", cookies={"auth_token": token})
        assert res.status_code == 200
        sites = res.json()["sites"]
        assert len(sites) >= 1
        assert any(s["name"] == "test-agent" for s in sites)


class TestIngest:
    async def test_ingest_allows_normal_request(self, client: AsyncClient, agent_key: str):
        res = await client.post(
            "/api/v1/agent/ingest",
            json={
                "src_ip": "10.0.0.1",
                "dst_ip": "192.168.1.1",
                "method": "GET",
                "uri": "/index.html",
                "user_agent": "Mozilla/5.0",
                "req_length": 200,
            },
            headers={"X-WAF-Agent-Key": agent_key},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["action"] in ("allow", "block")

    async def test_ingest_logs_to_db(self, client: AsyncClient, agent_key: str):
        await client.post(
            "/api/v1/agent/ingest",
            json={"src_ip": "10.0.0.2", "method": "POST", "uri": "/api/data", "user_agent": "test", "req_length": 50},
            headers={"X-WAF-Agent-Key": agent_key},
        )

        pool = get_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM waf_logs WHERE src_ip = '10.0.0.2'")
        assert row is not None
        assert row["method"] == "POST"
        assert row["uri"] == "/api/data"

    async def test_ingest_partial_payload_uses_defaults(self, client: AsyncClient, agent_key: str):
        res = await client.post(
            "/api/v1/agent/ingest",
            json={"src_ip": "10.0.0.3"},
            headers={"X-WAF-Agent-Key": agent_key},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["action"] in ("allow", "block")


class TestRateLimiter:
    async def test_rate_limit_exceeded(self, client: AsyncClient, agent_key: str):
        pool = get_pool()
        async with pool.acquire() as conn:
            site = await conn.fetchrow("SELECT id FROM sites WHERE agent_api_key = $1", agent_key)
            for i in range(100):
                await conn.execute(
                    "INSERT INTO waf_logs (site_id, src_ip, time, method, uri, score, action) "
                    "VALUES ($1, '10.0.0.99', NOW() - interval '0.4 second' * $2, 'GET', '/', 0.0, 'allow')",
                    site["id"], i,
                )

        res = await client.post(
            "/api/v1/agent/ingest",
            json={"src_ip": "10.0.0.99", "method": "GET", "uri": "/test"},
            headers={"X-WAF-Agent-Key": agent_key},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["rate_limited"] is True
        assert data["action"] == "block"

    async def test_rate_limit_not_exceeded(self, client: AsyncClient, agent_key: str):
        res = await client.post(
            "/api/v1/agent/ingest",
            json={"src_ip": "10.0.0.200", "method": "GET", "uri": "/test"},
            headers={"X-WAF-Agent-Key": agent_key},
        )
        assert res.status_code == 200
        data = res.json()
        assert data["rate_limited"] is False


class TestMetrics:
    async def test_record_metrics(self, client: AsyncClient, agent_key: str):
        res = await client.post(
            "/api/v1/agent/metrics",
            json={"cpu": 0.45, "ram": 0.62, "mbps": 100.5},
            headers={"X-WAF-Agent-Key": agent_key},
        )
        assert res.status_code == 200
        assert res.json()["status"] == "recorded"

    async def test_metrics_invalid_values(self, client: AsyncClient, agent_key: str):
        res = await client.post(
            "/api/v1/agent/metrics",
            json={"cpu": 1.5, "ram": 0.62, "mbps": 100.5},
            headers={"X-WAF-Agent-Key": agent_key},
        )
        assert res.status_code == 422


class TestRules:
    def test_sqli_detection(self):
        action, score = rules_evaluate("/search?q=1' OR '1'='1")
        assert action == "block"
        assert score >= 0.95

    def test_xss_detection(self):
        action, score = rules_evaluate("/comment?text=<script>alert(1)</script>")
        assert action == "block"
        assert score >= 0.95

    def test_normal_request(self):
        action, score = rules_evaluate("/index.html")
        assert action == "allow"
        assert score == 0.0

    def test_path_traversal(self):
        action, score = rules_evaluate("/files/../../../etc/passwd")
        assert action == "block"
        assert score >= 0.85

    def test_command_injection(self):
        action, score = rules_evaluate("/ping?host=;cat /etc/passwd")
        assert action == "block"
        assert score >= 0.99

    def test_no_false_positive_on_normal_path(self):
        action, score = rules_evaluate("/some-path/with-dashes")
        assert action == "allow"
        assert score == 0.0


class TestBotDetect:
    def test_known_bot(self):
        assert is_known_bot("Googlebot/2.1 (+http://www.google.com/bot.html)")

    def test_unknown_bot(self):
        assert not is_known_bot("curl/7.68.0")

    def test_headless_detected(self):
        cls, score = classify_user_agent("HeadlessChrome")
        assert cls == "headless"
        assert score == 0.60

    def test_crawler_detected(self):
        cls, score = classify_user_agent("Mozilla/5.0 (compatible; SemrushBot/2.0)")
        assert cls == "crawler"
        assert score == 0.40

    def test_empty_ua(self):
        cls, score = classify_user_agent("")
        assert cls == "empty"
        assert score == 0.30

    def test_normal_browser(self):
        cls, score = classify_user_agent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        assert cls == "browser"
        assert score == 0.0


class TestDashboard:
    async def test_dashboard_returns_expected_keys(self, client: AsyncClient, agent_key: str):
        from auth import JWT_SECRET, JWT_ALGORITHM
        import jwt as pyjwt

        token = pyjwt.encode({"sub": "admin", "role": "admin"}, JWT_SECRET, algorithm=JWT_ALGORITHM)
        res = await client.get("/api/dashboard", cookies={"auth_token": token})
        assert res.status_code == 200
        data = res.json()
        assert "status" in data
        assert "metrics" in data
        assert "flow_data" in data
        assert "history" in data
