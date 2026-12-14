
# schemas.py

from typing import Optional
from pydantic import BaseModel, Field


# --------------------------------------------------
# 1. Incoming chat request
# --------------------------------------------------

class ChatRequest(BaseModel):
    """Validates questions submitted to the Reg_RAG API."""

    question: str = Field(
        ...,
        min_length=3,
        description="Regulatory question submitted by the user."
    )

    document_id: Optional[str] = Field(
        default=None,
        description="Optional document ID used to filter retrieval."
    )


# --------------------------------------------------
# 2. Regulatory citation
# --------------------------------------------------

class CitationSchema(BaseModel):
    """Represents a resolved regulatory citation."""

    evidence_id: str
    chunk_id: Optional[str] = None
    source_filename: Optional[str] = None
    document_id: Optional[str] = None

    article_number: Optional[str] = None
    article_title: Optional[str] = None
    clause_number: Optional[str] = None

    page_start: Optional[int] = None
    page_end: Optional[int] = None
    source_pages: list[int] = Field(default_factory=list)

    content: Optional[str] = None


# --------------------------------------------------
# 3. Supporting evidence
# --------------------------------------------------

class SupportingEvidenceSchema(CitationSchema):
    """Represents evidence supplied to the LLM."""

    pass


# --------------------------------------------------
# 4. Retrieval statistics
# --------------------------------------------------

class RetrievalStatsSchema(BaseModel):
    """Records candidate counts across retrieval stages."""

    retrieved_candidates: int = 0
    reranked_candidates: int = 0
    selected_evidence: int = 0


# --------------------------------------------------
# 5. Chat response
# --------------------------------------------------

class ChatResponse(BaseModel):
    """Defines the response returned by the Reg_RAG API."""

    question: str
    answer: str

    status: str

    citations: list[CitationSchema] = Field(default_factory=list)

    supporting_evidence: list[SupportingEvidenceSchema] = Field(
        default_factory=list
    )

    citation_status: Optional[str] = None

    unknown_evidence_ids: list[str] = Field(default_factory=list)
    uncited_evidence_ids: list[str] = Field(default_factory=list)

    warnings: list[str] = Field(default_factory=list)

    retrieval_stats: RetrievalStatsSchema = Field(
        default_factory=RetrievalStatsSchema
    )

    timings: dict[str, float] = Field(default_factory=dict)


# --------------------------------------------------
# 6. Health check response
# --------------------------------------------------

class HealthResponse(BaseModel):
    """Defines the API health-check response."""

    application: str
    status: str
    version: str