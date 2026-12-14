
# main.py

import logging
from contextlib import asynccontextmanager
# main.py
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI

from src.api.dependencies import initialise_rag_pipeline
from src.api.routes import router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage RAG pipeline initialisation and shutdown."""

    app.state.rag_pipeline = initialise_rag_pipeline()

    logger.info("Reg_RAG API startup completed.")

    yield

    app.state.rag_pipeline = None

    logger.info("Reg_RAG API shutdown completed.")


app = FastAPI(
    title="Reg_RAG API",
    description="Local regulatory knowledge assistant API",
    version="1.0.0",
    lifespan=lifespan,
)

# Serve frontend static files
PROJECT_ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = PROJECT_ROOT / "web"

app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")

# Register API routes.
app.include_router(router)


@app.get("/health")
def health_check():

    return {
        "application": "Reg_RAG",
        "status": "healthy",
        "version": "1.0.0",
    }

# Serve browser chat interface
@app.get("/")
def root():
    return FileResponse(WEB_DIR / "templates" / "index.html")

''' 
@app.get("/")
def root():

    return {
        "message": "Welcome to Reg_RAG API",
        "documentation": "/docs",
    }

       
'''