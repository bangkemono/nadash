import asyncio
import re
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

_executor = ThreadPoolExecutor(max_workers=2)

# ── Known good bot UA patterns ──────────────────────────────────────────
_GOOD_BOTS: list[tuple[str, re.Pattern, str]] = [
    ("googlebot", re.compile(r"(?i)googlebot"), "googlebot.com"),
    ("bingbot",   re.compile(r"(?i)bingbot|bingpreview"), "search.msn.com"),
    ("slurp",     re.compile(r"(?i)slurp"), "yahoo.com"),
    ("duckduckbot", re.compile(r"(?i)duckduckbot"), "duckduckgo.com"),
    ("baiduspider", re.compile(r"(?i)baiduspider"), "baidu.com"),
    ("yandexbot",  re.compile(r"(?i)yandexbot"), "yandex.ru"),
    ("facebot",    re.compile(r"(?i)facebot|facebookexternalhit"), "facebook.com"),
    ("twitterbot", re.compile(r"(?i)twitterbot"), "twitter.com"),
]

# ── Known headless / automation UAs ─────────────────────────────────────
_HEADLESS = re.compile(r"(?i)(headless|phantom|selenium|puppet|playwright|chromium.*headless)")

# ── Known aggressive crawlers / scrapers ────────────────────────────────
_CRAWLERS = re.compile(r"(?i)(semrush|ahrefs|majestic|dotbot|rogerbot|exabot|webmeup|netcraft)")

# ── Bot verification cache: ip -> (is_verified, domain, expiry) ────────
_rdns_cache: dict[str, tuple[bool, str | None, float]] = {}
_RDNS_CACHE_TTL = 3600  # 1 hour


def _rdns_lookup(ip: str) -> tuple[bool, str | None]:
    try:
        hostname, _aliases, _ips = socket.gethostbyaddr(ip)
        return True, hostname
    except (socket.herror, socket.gaierror):
        return False, None
    except Exception:
        return False, None


async def verify_bot(ip: str, user_agent: str) -> tuple[Literal["verified", "spoofed", "unknown"], float]:
    ua = user_agent.strip()
    if not ua:
        return "unknown", 0.0

    matched_bot = None
    for name, pattern, expected_domain in _GOOD_BOTS:
        if pattern.search(ua):
            matched_bot = (name, expected_domain)
            break

    if matched_bot is None:
        return "unknown", 0.0

    name, expected_domain = matched_bot
    now = time.monotonic()
    cached = _rdns_cache.get(ip)
    if cached is not None and cached[2] > now:
        is_resolved, hostname = cached[0], cached[1]
    else:
        loop = asyncio.get_running_loop()
        is_resolved, hostname = await loop.run_in_executor(_executor, _rdns_lookup, ip)
        _rdns_cache[ip] = (is_resolved, hostname, now + _RDNS_CACHE_TTL)
        if len(_rdns_cache) > 10000:
            _rdns_cache.clear()

    if is_resolved and hostname and hostname.endswith(expected_domain):
        return "verified", 0.0
    elif is_resolved:
        return "spoofed", 0.75
    else:
        return "unknown", 0.10


def classify_user_agent(user_agent: str) -> tuple[str, float]:
    ua = user_agent.strip()
    if not ua:
        return "empty", 0.30

    if _CRAWLERS.search(ua):
        return "crawler", 0.40
    if _HEADLESS.search(ua):
        return "headless", 0.60

    for name, pattern, _domain in _GOOD_BOTS:
        if pattern.search(ua):
            return name, 0.0

    return "browser", 0.0


def is_known_bot(user_agent: str) -> bool:
    for _name, pattern, _domain in _GOOD_BOTS:
        if pattern.search(user_agent):
            return True
    return False
