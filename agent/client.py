import os, socket, json, re, tempfile
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

WAF_BACKEND = os.getenv("WAF_BACKEND_URL", "http://localhost:8000")
UPSTREAM_OVERRIDE = os.getenv("UPSTREAM_URL", "")
WAF_SITE_NAME = os.getenv("WAF_SITE_NAME", socket.gethostname())
WAF_CONFIG_FILE = os.getenv("WAF_CONFIG_FILE", "/tmp/waf_agent_config.json")
WAF_KEY = os.getenv("WAF_AGENT_KEY", "")
WAF_BOOTSTRAP_KEY = os.getenv("WAF_BOOTSTRAP_KEY", "")
_DEFAULT_UPSTREAM = "http://localhost:8090"

_http: httpx.AsyncClient | None = None
_live_key: str | None = None
_live_config: dict = {}

_FALLBACK_PATTERNS: list[tuple[str, re.Pattern, float]] = [
    ("sqli-union", re.compile(r"(?i)\bunion\b.*\bselect\b"), 0.99),
    ("sqli-or-tautology", re.compile(r"(?i)\bor\b\s+\d+\s*=\s*\d+"), 0.95),
    ("sqli-comment", re.compile(r"--"), 0.85),
    ("xss-script", re.compile(r"(?i)<script[^>]*>"), 0.95),
    ("xss-onerror", re.compile(r"(?i)onerror\s*="), 0.90),
    ("path-traversal", re.compile(r"\.\./"), 0.85),
    ("etc-passwd", re.compile(r"/etc/passwd"), 0.99),
    ("cmd-injection", re.compile(r"(?i)[;&|`]\s*(cat|rm|wget|curl|bash|sh|python)\b"), 0.99),
]


def _local_evaluate(uri: str, user_agent: str = "") -> tuple[str, float]:
    score = 0.0
    for _name, pattern, weight in _FALLBACK_PATTERNS:
        if pattern.search(uri):
            score = max(score, weight)
    if not user_agent.strip():
        score = max(score, 0.30)
    action = "block" if score >= 0.80 else "allow"
    return action, score


def _load_config() -> dict:
    cfg = {}
    if os.path.exists(WAF_CONFIG_FILE):
        try:
            with open(WAF_CONFIG_FILE) as f:
                raw = f.read().strip()
                if raw.startswith("{"):
                    cfg = json.loads(raw)
                else:
                    cfg["key"] = raw
        except (json.JSONDecodeError, OSError):
            print(f"WARNING: Corrupt config file {WAF_CONFIG_FILE}, starting fresh.")
    return cfg


def _save_config(cfg: dict):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(WAF_CONFIG_FILE) or ".")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(cfg, f)
        os.replace(tmp, WAF_CONFIG_FILE)
    except Exception:
        os.unlink(tmp)
        raise


def _resolve_upstream() -> str:
    if UPSTREAM_OVERRIDE:
        return UPSTREAM_OVERRIDE
    return _live_config.get("upstream_url", "") or _DEFAULT_UPSTREAM


async def _resolve_key() -> str:
    if WAF_KEY:
        _live_config["key"] = WAF_KEY
        _save_config(_live_config)
        return WAF_KEY

    cfg = _load_config()
    if cfg.get("key"):
        _live_config.update(cfg)
        return cfg["key"]
        _live_config["key"] = WAF_KEY
        _save_config(_live_config)
        return WAF_KEY

    headers = {}
    if WAF_BOOTSTRAP_KEY:
        headers["X-WAF-Bootstrap-Key"] = WAF_BOOTSTRAP_KEY
    reg_body = {"name": WAF_SITE_NAME, "target_ip": WAF_SITE_NAME}
    if UPSTREAM_OVERRIDE:
        reg_body["upstream_url"] = UPSTREAM_OVERRIDE
    async with httpx.AsyncClient(timeout=10.0) as c:
        res = await c.post(
            f"{WAF_BACKEND}/api/sites/",
            json=reg_body,
            headers=headers,
        )
        if res.status_code == 400:
            reg_body["name"] = f"{WAF_SITE_NAME}-{os.urandom(4).hex()}"
            res = await c.post(
                f"{WAF_BACKEND}/api/sites/",
                json=reg_body,
                headers=headers,
            )
        res.raise_for_status()
        body = res.json()
        _live_config["key"] = body["key"]
        if body.get("upstream_url"):
            _live_config["upstream_url"] = body["upstream_url"]
        _save_config(_live_config)
        return body["key"]


async def _refresh_config():
    key = _live_config.get("key")
    if not key:
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as c:
            res = await c.get(
                f"{WAF_BACKEND}/api/sites/config",
                headers={"X-WAF-Agent-Key": key},
            )
            if res.status_code == 200:
                body = res.json()
                if body.get("upstream_url"):
                    _live_config["upstream_url"] = body["upstream_url"]
                    _save_config(_live_config)
    except Exception as e:
        print(f"WARNING: Config fetch failed: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _http, _live_key
    try:
        _live_key = await _resolve_key()
        await _refresh_config()
        upstream = _resolve_upstream()
        print(f"Agent registered as '{WAF_SITE_NAME}', key: {_live_key[:20]}...")
        if upstream:
            print(f"Upstream: {upstream}")
        else:
            print("WARNING: No upstream URL configured. Set UPSTREAM_URL env var or configure via dashboard.")
    except Exception as e:
        print(f"WAF auto-registration failed: {e}. Using fallback.")
        _live_key = "sk_live_fallback"
    _http = httpx.AsyncClient(timeout=30.0)
    yield
    if _http:
        await _http.aclose()


app = FastAPI(title="WAF Edge Agent", lifespan=lifespan)


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
async def proxy(request: Request, path: str):
    body = await request.body()
    uri = f"/{path}" + (f"?{request.url.query}" if request.url.query else "")

    forwarded = request.headers.get("x-forwarded-for", "")
    real_ip = request.headers.get("x-real-ip", "")
    src_ip = (
        forwarded.split(",")[0].strip()
        if forwarded
        else real_ip if real_ip
        else request.client.host if request.client
        else "0.0.0.0"
    )

    payload = {
        "src_ip": src_ip,
        "dst_ip": request.url.hostname or "0.0.0.0",
        "method": request.method,
        "uri": uri,
        "user_agent": request.headers.get("user-agent", ""),
        "req_length": len(body),
    }

    try:
        res = await _http.post(
            f"{WAF_BACKEND}/api/v1/agent/ingest",
            json=payload,
            headers={"X-WAF-Agent-Key": _live_key},
            timeout=2.0,
        )
        verdict = res.json()
        if verdict.get("action") == "block":
            return JSONResponse(
                status_code=403,
                content={"error": "Blocked by WAF", "score": verdict.get("score")},
            )
    except Exception as e:
        print(f"WAF unreachable: {e}. Running local fallback check.")
        ua = request.headers.get("user-agent", "")
        fallback_action, fallback_score = _local_evaluate(uri, ua)
        if fallback_action == "block":
            return JSONResponse(
                status_code=403,
                content={"error": "Blocked by local WAF rules", "score": fallback_score},
            )

    upstream_url = f"{_resolve_upstream()}{uri}"
    headers = {k: v for k, v in request.headers.items() if k.lower() not in ("host", "content-length")}

    try:
        resp = await _http.request(
            request.method,
            upstream_url,
            headers=headers,
            content=body,
            timeout=30.0,
        )
        return Response(
            content=resp.content,
            status_code=resp.status_code,
            headers=dict(resp.headers),
        )
    except httpx.RequestError as e:
        return JSONResponse(
            status_code=502,
            content={"error": f"Upstream unreachable: {e}"},
        )
