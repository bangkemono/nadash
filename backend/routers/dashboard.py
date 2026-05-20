import asyncio
from fastapi import APIRouter, Depends
from db import get_pool
from dependencies import verify_admin

router = APIRouter(prefix="/api", tags=["dashboard"], dependencies=[Depends(verify_admin)])

TS = "time > NOW() - INTERVAL '24 hours'"


def _fmt_time(val):
    return val.isoformat() if hasattr(val, "isoformat") else str(val)


@router.get("/dashboard")
async def dashboard():
    pool = get_pool()

    async def count_stats():
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"SELECT COUNT(*) as total, COUNT(*) FILTER (WHERE action = 'block') as blocked FROM waf_logs WHERE {TS}"
            )
            return (row["total"] or 0, row["blocked"] or 0)

    async def top_ips():
        async with pool.acquire() as conn:
            return await conn.fetch(
                f"SELECT src_ip, COUNT(*) as cnt FROM waf_logs WHERE {TS} GROUP BY src_ip ORDER BY cnt DESC LIMIT 8"
            )

    async def methods():
        async with pool.acquire() as conn:
            return await conn.fetch(
                f"SELECT method, COUNT(*) as cnt FROM waf_logs WHERE {TS} GROUP BY method ORDER BY cnt DESC"
            )

    async def recent():
        async with pool.acquire() as conn:
            return await conn.fetch(
                """SELECT w.time, w.method, w.uri, w.score, s.name as site_name
                   FROM waf_logs w JOIN sites s ON w.site_id = s.id
                   ORDER BY w.time DESC LIMIT 20"""
            )

    async def score_history():
        async with pool.acquire() as conn:
            return await conn.fetch(
                "SELECT time, score FROM waf_logs WHERE time > NOW() - INTERVAL '1 hour' ORDER BY time ASC LIMIT 60"
            )

    async def metrics():
        async with pool.acquire() as conn:
            return await conn.fetch(
                "SELECT cpu, ram, mbps FROM history ORDER BY time DESC LIMIT 1"
            )

    async def traffic_volume():
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                f"""SELECT time_bucket('5 minutes', time) AS t,
                           COUNT(*) AS total,
                           COUNT(*) FILTER (WHERE action = 'block') AS blocked
                    FROM waf_logs WHERE {TS} GROUP BY t ORDER BY t"""
            )
            return rows

    async def top_endpoints():
        async with pool.acquire() as conn:
            return await conn.fetch(
                f"SELECT uri, COUNT(*) AS cnt FROM waf_logs WHERE {TS} AND action = 'block' GROUP BY uri ORDER BY cnt DESC LIMIT 10"
            )

    async def action_breakdown():
        async with pool.acquire() as conn:
            return await conn.fetch(
                f"SELECT action, COUNT(*) AS cnt FROM waf_logs WHERE {TS} GROUP BY action ORDER BY cnt DESC"
            )

    async def recent_blocks():
        async with pool.acquire() as conn:
            return await conn.fetch(
               f"SELECT time, src_ip, method, uri, score, location FROM waf_logs WHERE action = 'block' AND {TS} ORDER BY time DESC LIMIT 25"
            )

    (total, blocked), top_ips_res, methods_res, recent_res, score_hist, metrics_res, traffic_res, endpoints_res, actions_res, blocks_res = await asyncio.gather(
        count_stats(), top_ips(), methods(), recent(), score_history(), metrics(), traffic_volume(), top_endpoints(), action_breakdown(), recent_blocks(),
    )

    latest_metrics = dict(metrics_res[0]) if metrics_res else {"cpu": 0, "ram": 0, "mbps": 0}

    pps = round(total / 86400) if total > 0 else 0

    return {
        "status": "ACTIVE",
        "score": score_hist[-1]["score"] if score_hist else 0.0,
        "alert": "System Normal" if blocked == 0 else f"{blocked} requests blocked in 24h",
        "metrics": {
            "cpu": round(latest_metrics["cpu"] * 100, 1),
            "mbps": round(latest_metrics["mbps"], 1),
            "pps": pps,
            "total": total,
            "blocked": blocked,
        },
        "flow_data": {
            "top_ips": [{"label": r["src_ip"], "value": r["cnt"]} for r in top_ips_res],
            "http_methods": [{"label": r["method"], "value": r["cnt"]} for r in methods_res],
            "waf_requests": [{"uri": r["uri"], "method": r["method"], "score": r["score"], "site_name": r["site_name"]} for r in recent_res],
            "waf_blocked": blocked,
        },
        "history": [
            {"time": _fmt_time(r["time"]), "score": r["score"]}
            for r in score_hist
        ],
        "traffic_volume": [
            {"time": _fmt_time(r["t"]), "total": r["total"], "blocked": r["blocked"]}
            for r in traffic_res
        ],
        "top_endpoints": [{"uri": r["uri"], "count": r["cnt"]} for r in endpoints_res],
        "action_breakdown": [{"action": r["action"], "count": r["cnt"]} for r in actions_res],
        "recent_blocks": [
            {"time": _fmt_time(r["time"]), "src_ip": r["src_ip"], "method": r["method"], "uri": r["uri"], "score": r["score"], "location": r["location"]}
            for r in blocks_res
        ],
    }
