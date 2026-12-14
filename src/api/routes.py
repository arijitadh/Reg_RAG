
# routes.py

import logging

from fastapi import APIRouter, Depends, HTTPException

from src.api.dependencies import get_rag_pipeline
from src.api.schemas import (
    ChatRequest,
    ChatResponse,
    RetrievalStatsSchema,
)
from src.application.rag_pipeline import RAGPipeline

logger = logging.getLogger(__name__)

router = APIRouter()


# --------------------------------------------------
# POST /chat
# Submit a regulatory question to Reg_RAG.
# --------------------------------------------------

@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    pipeline: RAGPipeline = Depends(get_rag_pipeline),
):
    """Execute the RAG pipeline and return the answer."""

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    document_id = (
        request.document_id.strip()
        if request.document_id
        else None
    )

    try:
        logger.info(
            "API chat request received. Document filter: %s",
            document_id or "All documents",
        )

        # Execute the existing RAG pipeline.
        result = pipeline.run(
            query=question,
            document_id=document_id,
        )

        # Determine whether the LLM supplied explicit citations.
        citation_status = (
            "EXPLICIT_CITATIONS"
            if result["citations"]
            else "NO_EXPLICIT_CITATIONS"
        )

        # Prepare retrieval statistics.
        retrieval_stats = RetrievalStatsSchema(
            retrieved_candidates=result["retrieved_count"],
            reranked_candidates=result["reranked_count"],
            selected_evidence=result["evidence_count"],
        )

        # Construct the API response.
        response = ChatResponse(
            question=result["query"],
            answer=result["answer"],
            status=result["status"],
            citations=result["citations"],
            supporting_evidence=result["supporting_evidence"],
            citation_status=citation_status,
            unknown_evidence_ids=result["unknown_evidence_ids"],
            uncited_evidence_ids=result["uncited_evidence_ids"],
            warnings=result["warnings"],
            retrieval_stats=retrieval_stats,
            timings=result["timings"],
        )

        logger.info("API chat request completed successfully.")

        return response

    except HTTPException:
        raise

    except Exception:
        logger.exception("API chat request failed.")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the regulatory question."
        )