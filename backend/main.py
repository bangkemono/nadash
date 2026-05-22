import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config import CORS_ORIGINS
from db import init_pool, close_pool
from ml import MLDetector
from routers import sites, ingest, dashboard, history, export, modules, ipban


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_pool()
    ae_type = os.getenv("WAF_AE_TYPE", "lstm")
    clf_type = os.getenv("WAF_CLF_TYPE", "iforest")
    app.state.ml = MLDetector(ae_type=ae_type, classifier=clf_type)
    print(f"ML detector loaded: {ae_type} ae + {clf_type}")
    yield
    await close_pool()


app = FastAPI(title="WAF Backend", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sites.router)
app.include_router(ingest.router)
app.include_router(dashboard.router)
app.include_router(history.router)
app.include_router(export.router)
app.include_router(modules.router)
app.include_router(ipban.router)
app.include_router(ipban.flagged_router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
