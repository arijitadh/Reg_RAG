
# dependencies.py

import logging

from fastapi import Request, HTTPException

from pipelines.run_rag_pipeline import initialise_pipeline
from src.application.rag_pipeline import RAGPipeline

logger = logging.getLogger(__name__)


def initialise_rag_pipeline() -> RAGPipeline:
    """Initialise the complete RAG pipeline."""

    logger.info("Initialising RAG pipeline for FastAPI.")

    pipeline = initialise_pipeline()

    logger.info("FastAPI RAG pipeline initialised successfully.")

    return pipeline


def get_rag_pipeline(request: Request) -> RAGPipeline:
    """Retrieve the shared RAG pipeline from application state."""

    pipeline = getattr(request.app.state, "rag_pipeline", None)

    if pipeline is None:
        logger.error("RAG pipeline is not available.")

        raise HTTPException(
            status_code=503,
            detail="Reg_RAG pipeline is not available."
        )

    return pipeline