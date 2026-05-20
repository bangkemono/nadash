from fastapi import APIRouter, Depends, Request
from dependencies import verify_admin
from geo import _get_reader

router = APIRouter(prefix="/api/modules", tags=["modules"], dependencies=[Depends(verify_admin)])


@router.get("/")
async def get_modules(request: Request):
    ml = getattr(request.app.state, "ml", None)
    ml_loaded = ml is not None and hasattr(ml, "encoder") and hasattr(ml, "clf")
    geo_reader = _get_reader()
    geo_loaded = geo_reader is not None

    return [
        {
            "name": "ML Anomaly Detector",
            "status": "active" if ml_loaded else "error",
            "desc": "LSTM/GRU autoencoder + Isolation Forest/One-Class SVM trained on normal HTTP request patterns.",
        },
        {
            "name": "Signature Detection",
            "status": "active",
            "desc": "Regex-based attack pattern matching for SQLi, XSS, path traversal, and command injection.",
        },
        {
            "name": "Bot Detection",
            "status": "active",
            "desc": "UA classification + rDNS verification for known good bots (Googlebot, Bingbot, etc.) and headless/crawler detection.",
        },
        {
            "name": "Rate Limiter",
            "status": "active",
            "desc": "Sliding-window per-IP rate limiting (60s / 100 req) to mitigate brute force and DDoS attempts.",
        },
        {
            "name": "IP Geolocation",
            "status": "active" if geo_loaded else "standby",
            "desc": "Geographic lookup of source IPs using MaxMind GeoLite2 database for threat context.",
        },
        {
            "name": "NetFlow Sensor",
            "status": "standby",
            "desc": "Listens for NetFlow v5 datagrams on UDP 9995 for L3/L4 flow analysis.",
        },
        {
            "name": "Suricata Integration",
            "status": "standby",
            "desc": "Correlates Suricata EVE alerts with WAF telemetry for hybrid detection.",
        },
    ]
