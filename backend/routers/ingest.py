import json
from urllib.parse import unquote
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Request
from schemas import IngestPayload, IngestResponse
from dependencies import verify_agent
from rules import evaluate as rules_evaluate
from bot_detect import classify_user_agent, verify_bot, is_known_bot
from ratelimit import check_rate_limit
from geo import lookup as geo_lookup
from db import get_pool

router = APIRouter(prefix="/api/v1/agent", tags=["ingest"])


class MetricsPayload(BaseModel):
    cpu: float = Field(ge=0, le=1)
    ram: float = Field(ge=0, le=1)
    mbps: float = Field(ge=0)


@router.post("/ingest", response_model=IngestResponse)
async def ingest(request: Request, payload: IngestPayload, site: dict = Depends(verify_agent)):
    ml = request.app.state.ml

    decoded_uri = unquote(payload.uri)

    # ML detection on reconstructed HTTP request line
    payload_str = f"{payload.method} {decoded_uri} HTTP/1.1"
    ml_action, ml_score = await ml.predict_async(payload_str)

    # Regex-based rules as supplement
    rules_action, rules_score = rules_evaluate(decoded_uri)

    # Bot detection (UA classification + rDNS verification for known bots)
    bot_class, bot_score = classify_user_agent(payload.user_agent)
    if is_known_bot(payload.user_agent) and payload.src_ip != "0.0.0.0":
        bot_verdict, rdns_score = await verify_bot(payload.src_ip, payload.user_agent)
        bot_score = max(bot_score, rdns_score)

    action = "block" if ml_action == "block" or rules_action == "block" else "allow"
    score = max(ml_score, rules_score, bot_score)

    pool = get_pool()
    async with pool.acquire() as conn:
        rate_limited, req_count = await check_rate_limit(conn, payload.src_ip)
        if rate_limited:
            action = "block"
            score = max(score, 0.80)

        geo = geo_lookup(payload.src_ip)

        enriched_location = {**geo, "bot": bot_class}

        await conn.execute(
            """INSERT INTO waf_logs
               (site_id, src_ip, dst_ip, action, score, method, uri, user_agent, req_length, location, rate_limited)
               VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)""",
            site["id"],
            payload.src_ip,
            payload.dst_ip,
            action,
            score,
            payload.method,
            payload.uri,
            payload.user_agent,
            payload.req_length,
            json.dumps(enriched_location),
            rate_limited,
        )

    return IngestResponse(
        action=action,
        score=score,
        rate_limited=rate_limited,
        location=enriched_location,
    )


@router.post("/metrics")
async def metrics(payload: MetricsPayload, site: dict = Depends(verify_agent)):
    pool = get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO history (site_id, cpu, ram, mbps) VALUES ($1, $2, $3, $4)",
            site["id"], payload.cpu, payload.ram, payload.mbps,
        )
    return {"status": "recorded"}
