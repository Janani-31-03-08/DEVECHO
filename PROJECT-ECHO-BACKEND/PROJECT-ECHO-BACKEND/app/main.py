import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from ai_engine.generation.adaption_client import is_adaption_configured
from app.config import get_settings
from app.database import init_db
from app.intelligence.evidence_qa import prewarm_embedding_model
from app.routes import dashboard, documents, intelligence, knowledge
from app.utils.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    init_db()
    await run_in_threadpool(prewarm_embedding_model)
    logger.info("Project ECHO Backend initialized.")
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-Powered Organizational Memory Platform Backend",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(knowledge.router)
app.include_router(intelligence.router)
app.include_router(dashboard.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "adaption_configured": is_adaption_configured(),
    }
