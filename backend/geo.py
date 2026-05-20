import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_GEO_DB_PATH = os.getenv("GEOIP_DB_PATH", "/app/models/GeoLite2-City.mmdb")
_reader = None


def _get_reader():
    global _reader
    if _reader is not None:
        return _reader
    path = Path(_GEO_DB_PATH)
    if not path.exists():
        logger.warning("GeoIP database not found at %s", path)
        return None
    try:
        import maxminddb
        _reader = maxminddb.open_database(str(path), maxminddb.MODE_AUTO)
    except Exception as e:
        logger.error("Failed to open GeoIP database: %s", e)
        return None
    return _reader


def lookup(ip: str) -> dict:
    reader = _get_reader()
    if not reader:
        return {"country": "Unknown", "city": "Unknown"}
    try:
        result = reader.get(ip)
        if not result:
            return {"country": "Unknown", "city": "Unknown"}
        country = (result.get("country") or {}).get("names", {}).get("en", "Unknown")
        city = (result.get("city") or {}).get("names", {}).get("en", "Unknown")
        return {"country": country, "city": city}
    except Exception as e:
        logger.error("GeoIP lookup failed for %s: %s", ip, e)
        return {"country": "Unknown", "city": "Unknown"}
