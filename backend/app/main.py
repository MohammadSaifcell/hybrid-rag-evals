from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.db import init_db, engine
from app.routes import router

from app.auth_routes import router as auth_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await engine.dispose()

app = FastAPI(title=settings.app_name, version="0.1.0",
              description="Hybrid BM25 + pgvector retrieval with grounded PDF citations.",
              lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
                   allow_credentials=False, allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type", "Authorization"])
app.include_router(router, prefix=settings.api_prefix)

app.include_router(auth_router, prefix=settings.api_prefix)

@app.get("/")
async def root():
    return {"name": settings.app_name, "docs": "/docs", "health": f"{settings.api_prefix}/health"}
