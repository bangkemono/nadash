import os
import csv
import httpx
from fastapi import FastAPI, Request, Response
from ml_logic import load_waf_components, is_malicious

app = FastAPI()
MODE = os.getenv("MODE", "TRAINING")
TARGET_URL = os.getenv("TARGET_URL", "http://svelte-app:5173")
CSV_FILE = '/app/data/real_traffic.csv'

# Initialize models
tokenizer, encoder, oc_svm = load_waf_components()

@app.middleware("http")
async def waf_middleware(request: Request, call_next):
    # 1. Reconstruct L7 Payload
    method, path, query = request.method, request.url.path, request.url.query
    payload = f"{method} {path}?{query} HTTP/1.1" if query else f"{method} {path} HTTP/1.1"

    # 2. TRAINING MODE: Log to CSV
    if MODE == "TRAINING":
        if not os.path.exists(CSV_FILE):
            with open(CSV_FILE, 'w') as f: f.write("payload,label\n")
        with open(CSV_FILE, 'a') as f:
            csv.writer(f).writerow([payload, 0])
    
    # 3. PRODUCTION MODE: Inspect Anomaly
    elif MODE == "PRODUCTION":
        if is_malicious(payload, tokenizer, encoder, oc_svm):
            return Response(content="Blocked by NADash WAF", status_code=403)

    # 4. Proxy to Svelte App
    async with httpx.AsyncClient() as client:
        url = f"{TARGET_URL}{path}" + (f"?{query}" if query else "")
        req_body = await request.body()
        resp = await client.request(method, url, headers=dict(request.headers), content=req_body)
        return Response(content=resp.content, status_code=resp.status_code, headers=dict(resp.headers))

