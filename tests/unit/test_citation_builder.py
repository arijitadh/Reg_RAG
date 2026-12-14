
# test_citation_builder.py

import pytest

from src.models.context import AssembledContext, ContextEvidence
from src.generation.citation_builder import CitationBuilder


@pytest.fixture
def sample_context():

    evidence = [
        ContextEvidence(
            evidence_id="EVIDENCE_001",
            chunk_id="chunk_001",
            content="The Board shall oversee the credit risk framework.",
            source_filename="CBUAE_EN_5996_VER1.pdf",
            document_id="doc_5996",
            article_number="Article 2",
            article_title="Board of Directors",
            clause_number=None,
            page_start=8,
            page_end=9,
            source_pages=[8, 9],
            rerank_rank=1,
            rerank_score=5.2,
            fused_rank=1,
            source="HYBRID",
            metadata={},
            estimated_tokens=20
        ),
        ContextEvidence(
            evidence_id="EVIDENCE_002",
            chunk_id="chunk_002",
            content="Management shall implement the approved framework.",
            source_filename="CBUAE_EN_5996_VER1.pdf",
            document_id="doc_5996",
            article_number="Article 3",
            article_title="Management Responsibilities",
            clause_number="3.1",
            page_start=10,
            page_end=10,
            source_pages=[10],
            rerank_rank=2,
            rerank_score=4.8,
            fused_rank=2,
            source="HYBRID",
            metadata={},
            estimated_tokens=15
        )
    ]

    return AssembledContext(
        query="What are the Board's responsibilities?",
        evidence=evidence,
        formatted_context="Test context",
        evidence_count=2,
        estimated_tokens=35,
        token_budget=4096,
        excluded_chunks=[],
        assembly_warnings=[]
    )


def test_single_valid_citation(sample_context):

    builder = CitationBuilder()

    result = builder.build(
        "The Board oversees credit risk [EVIDENCE_001].",
        sample_context
    )

    assert len(result["citations"]) == 1
    assert result["citations"][0]["article_number"] == "Article 2"
    assert result["citations"][0]["source_filename"] == "CBUAE_EN_5996_VER1.pdf"


def test_multiple_citations(sample_context):

    builder = CitationBuilder()

    result = builder.build(
        "The Board oversees the framework [EVIDENCE_001]. "
        "Management implements it [EVIDENCE_002].",
        sample_context
    )

    assert len(result["citations"]) == 2
    assert result["unknown_evidence_ids"] == []


def test_unknown_citation_id(sample_context):

    builder = CitationBuilder()

    result = builder.build(
        "This requirement is stated in [EVIDENCE_999].",
        sample_context
    )

    assert len(result["citations"]) == 0
    assert result["unknown_evidence_ids"] == ["EVIDENCE_999"]
    assert len(result["warnings"]) > 0


def test_no_citations(sample_context):

    builder = CitationBuilder()

    result = builder.build(
        "The Board oversees the credit risk framework.",
        sample_context
    )

    assert result["citations"] == []
    assert result["uncited_evidence_ids"] == [
        "EVIDENCE_001", "EVIDENCE_002"
    ]
    assert len(result["warnings"]) > 0


def test_missing_metadata(sample_context):

    builder = CitationBuilder()

    evidence = sample_context.evidence[0].model_copy(
        update={
            "source_filename": None,
            "article_number": None,
            "page_start": None,
            "page_end": None,
            "source_pages": []
        }
    )

    modified_context = sample_context.model_copy(
        update={"evidence": [evidence]}
    )

    result = builder.build(
        "The Board oversees the framework [EVIDENCE_001].",
        modified_context
    )

    citation = result["citations"][0]

    assert citation["source_filename"] is None
    assert citation["article_number"] is None
    assert citation["page_start"] is None


def test_duplicate_citations(sample_context):

    builder = CitationBuilder()

    result = builder.build(
        "The Board oversees the framework [EVIDENCE_001]. "
        "This is further supported by [EVIDENCE_001].",
        sample_context
    )

    assert len(result["citations"]) == 1