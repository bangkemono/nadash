from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
import csv
import os

app = FastAPI()
csv_file = '../data/real_traffic.csv'

# Initialize the CSV with headers if it doesn't exist
if not os.path.exists(csv_file):
    with open(csv_file, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['payload', 'label'])

@app.middleware("http")
async def log_l7_traffic(request: Request, call_next):
    # 1. Reconstruct the raw HTTP String
    method = request.method
    url_path = request.url.path
    query = request.url.query
    
    # We'll hardcode HTTP/1.1 for the string reconstruction to match our training format
    if query:
        raw_payload = f"{method} {url_path}?{query} HTTP/1.1"
    else:
        raw_payload = f"{method} {url_path} HTTP/1.1"
        
    print(f"Captured: {raw_payload}")
    
    # 2. Append to our CSV (label 0 for normal traffic)
    # Note: We are assuming all traffic captured in this phase is 'normal' for training purposes
    with open(csv_file, mode='a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([raw_payload, 0])
        
    # 3. Pass the request through
    response = await call_next(request)
    return response

# A dummy frontend to give us something to click around on
@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <html>
        <body>
            <h1>Data Gathering Honeypot</h1>
            <ul>
                <li><a href="/login">Login Page</a></li>
                <li><a href="/dashboard?user=admin&theme=dark">Dashboard</a></li>
                <li><a href="/api/v1/health">Health Check API</a></li>
                <li><a href="/assets/style.css">Stylesheet</a></li>
            </ul>
        </body>
    </html>
    """

@app.get("/{path:path}")
async def catch_all(path: str):
    return {"status": "ok", "path": path}
