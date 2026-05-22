import os, socket, json, re, tempfile, subprocess, asyncio
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse

WAF_BACKEND = os.getenv("WAF_BACKEND_URL", "http://localhost:8000")
UPSTREAM_OVERRIDE = os.getenv("UPSTREAM_URL", "")
WAF_SITE_NAME = os.getenv("WAF_SITE_NAME", socket.gethostname())
WAF_CONFIG_FILE = os.getenv("WAF_CONFIG_FILE", "/tmp/waf_agent_config.json")
WAF_KEY = os.getenv("WAF_AGENT_KEY", "")
WAF_BOOTSTRAP_KEY = os.getenv("WAF_BOOTSTRAP_KEY", "")
_DEFAULT_UPSTREAM = "http://localhost:8090"

WAF_CHAIN = "WAF_AGENT"

_http: httpx.AsyncClient | None = None
_live_key: str | None = None
_live_config: dict = {}

_banned_ips: set[str] = set()
_whitelisted_ips: set[str] = set()
_iptables_available: bool | None = None

_BLOCK_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Access Denied — WAF</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f172a; color: #f8fafc; display: flex; align-items: center; justify-content: center; min-height: 100vh; }}
  .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 1rem; padding: 3rem; max-width: 480px; text-align: center; }}
  .shield {{ font-size: 3rem; margin-bottom: 1rem; }}
  h1 {{ font-size: 1.75rem; font-weight: 800; margin-bottom: 0.5rem; }}
  p {{ color: #94a3b8; margin-bottom: 0.5rem; line-height: 1.6; }}
  .score {{ display: inline-block; background: #dc2626; color: #fff; font-size: 0.75rem; font-weight: 700; padding: 0.25rem 0.75rem; border-radius: 9999px; margin-top: 1rem; }}
  .ref {{ font-size: 0.75rem; color: #64748b; margin-top: 1.5rem; }}
</style>
</head>
<body>
<div class="card">
  <div class="shield">&#128737;</div>
  <h1>Access Denied</h1>
  <p>This request has been blocked by the Web Application Firewall.</p>
  <p>If you believe this is a mistake, contact the site administrator.</p>
  <div class="score">Blocked</div>
  <div class="ref">IP: {ip}</div>
</div>
</body>
</html>"""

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


def _block_page(ip: str = "0.0.0.0") -> str:
    return _BLOCK_HTML.format(ip=ip)


def _check_iptables() -> bool:
    global _iptables_available
    if _iptables_available is not None:
        return _iptables_available
    try:
        subprocess.run(
            ["iptables", "-L", "-n"],
            capture_output=True, timeout=5,
        )
        _iptables_available = True
    except Exception:
        _iptables_available = False
    return _iptables_available


def _ensure_chain():
    if not _check_iptables():
        return
    try:
        subprocess.run(
            ["iptables", "-N", WAF_CHAIN],
            capture_output=True, timeout=5,
        )
    except Exception:
        pass
    try:
        out = subprocess.run(
            ["iptables", "-C", "INPUT", "-j", WAF_CHAIN],
            capture_output=True, timeout=5,
        )
        if out.returncode != 0:
            subprocess.run(
                ["iptables", "-I", "INPUT", "-j", WAF_CHAIN],
                capture_output=True, timeout=5,
            )
    except Exception:
        pass


def _iptables_add(ip: str, target: str = "DROP"):
    if not _check_iptables():
        return False
    try:
        out = subprocess.run(
            ["iptables", "-C", WAF_CHAIN, "-s", ip, "-j", target],
            capture_output=True, timeout=5,
        )
        if out.returncode == 0:
            return True
        subprocess.run(
            ["iptables", "-A", WAF_CHAIN, "-s", ip, "-j", target],
            capture_output=True, timeout=5,
        )
        return True
    except Exception:
        return False


def _iptables_remove(ip: str):
    if not _check_iptables():
        return False
    for target in ("DROP", "ACCEPT"):
        try:
            subprocess.run(
                ["iptables", "-D", WAF_CHAIN, "-s", ip, "-j", target],
                capture_output=True, timeout=5,
            )
        except Exception:
            pass
    return True


def _iptables_sync():
    """Sync iptables rules with in-memory ban lists."""
    if not _check_iptables():
        return
    _ensure_chain()
    try:
        out = subprocess.run(
            ["iptables", "-L", WAF_CHAIN, "-n"],
            capture_output=True, text=True, timeout=5,
        )
        existing = set()
        for line in out.stdout.splitlines():
            m = re.match(r"\s+DROP\s+.*?\s+(\S+)", line)
            if m:
                existing.add(m.group(1))
            m = re.match(r"\s+ACCEPT\s+.*?\s+(\S+)", line)
            if m:
                existing.add(m.group(1))
        for ip in _banned_ips:
            if ip not in existing:
                _iptables_add(ip, "DROP")
            existing.discard(ip)
        for ip in _whitelisted_ips:
            if ip not in existing:
                _iptables_add(ip, "ACCEPT")
            existing.discard(ip)
        for ip in existing:
            _iptables_remove(ip)
    except Exception:
        pass


async def _sync_bans():
    """Fetch latest bans from backend."""
    global _banned_ips, _whitelisted_ips
    key = _live_config.get("key")
    if not key:
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as c:
            res = await c.post(
                f"{WAF_BACKEND}/api/ipbans/sync",
                headers={"X-WAF-Agent-Key": key},
            )
            if res.status_code == 200:
                data = res.json()
                new_banned = set()
                new_whitelisted = set()
                for b in data.get("bans", []):
                    if b["list"] == "blacklist":
                        new_banned.add(b["ip"])
                    elif b["list"] == "whitelist":
                        new_whitelisted.add(b["ip"])
                _banned_ips = new_banned
                _whitelisted_ips = new_whitelisted
                _iptables_sync()
    except Exception:
        pass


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
        print(f"WAF registration failed: {e}. Using fallback.")
        _live_key = "sk_live_fallback"
    _http = httpx.AsyncClient(timeout=30.0)
    if _check_iptables():
        _ensure_chain()
        print("iptables available — managing kernel-level IP bans")
    else:
        print("iptables not available — using application-level IP bans only")
    await _sync_bans()

    async def _periodic_sync():
        while True:
            await asyncio.sleep(15)
            await _sync_bans()

    task = asyncio.create_task(_periodic_sync())
    yield
    task.cancel()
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

    # IP ban/whitelist check (fast in-memory lookup)
    if src_ip in _whitelisted_ips:
        upstream_url = f"{_resolve_upstream()}{uri}"
        headers = {k: v for k, v in request.headers.items() if k.lower() not in ("host", "content-length")}
        try:
            resp = await _http.request(
                request.method, upstream_url,
                headers=headers, content=body, timeout=30.0,
            )
            return Response(content=resp.content, status_code=resp.status_code, headers=dict(resp.headers))
        except httpx.RequestError as e:
            return JSONResponse(status_code=502, content={"error": f"Upstream unreachable: {e}"})
    if src_ip in _banned_ips:
        return HTMLResponse(
            content=_block_page(ip=src_ip),
            status_code=403,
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
            return HTMLResponse(
                content=_block_page(ip=src_ip),
                status_code=403,
            )
    except Exception as e:
        print(f"WAF unreachable: {e}. Running local fallback check.")
        ua = request.headers.get("user-agent", "")
        fallback_action, fallback_score = _local_evaluate(uri, ua)
        if fallback_action == "block":
            return HTMLResponse(
                content=_block_page(ip=src_ip),
                status_code=403,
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
