
# test_context_assembler.py

import pytest

from src.models.retrieval_result import RankedHit
from src.generation.evidence_selector import EvidenceSelector
from src.generation.context_formatter import ContextFormatter
from src.generation.context_assembler import ContextAssembler


def create_candidate(chunk_id, content, rank):

    return RankedHit(
        chunk_id=chunk_id,
        fused_rank=rank,
        rerank_rank=rank,
        rerank_score=7.5 - rank,
        score=0.03,
        source="DENSE+SPARSE",
        content=content,
        metadata={
            "source_filename": "CBUAE_EN_5996_VER1.pdf",
            "document_id": "CBUAE_EN_5996_VER1",
            "article_number": "2",
            "clause_number": f"2.{rank}",
            "source_pages": [3, 4],
        },
    )


def create_assembler():

    return ContextAssembler(
        evidence_selector=EvidenceSelector(max_evidence=5),
        context_formatter=ContextFormatter(),
    )


def test_context_assembly():

    candidates = [
        create_candidate("CHUNK_1", "Board responsibilities.", 1),
        create_candidate("CHUNK_2", "Credit risk management.", 2),
    ]

    result = create_assembler().assemble(
        query="What are the Board's responsibilities?",
        candidates=candidates,
    )

    assert result.evidence_count == 2
    assert len(result.evidence) == 2
    assert "REGULATORY EVIDENCE" in result.formatted_context
    assert result.query == "What are the Board's responsibilities?"


def test_excluded_chunks():

    candidates = [
        create_candidate("CHUNK_1", "Evidence one.", 1),
        create_candidate("CHUNK_2", "Evidence two.", 2),
        create_candidate("CHUNK_3", "Evidence three.", 3),
    ]

    result = create_assembler().assemble(
        query="Test query",
        candidates=candidates,
    )

    assert result.excluded_chunks == []


def test_empty_candidates():

    result = create_assembler().assemble(
        query="Test query",
        candidates=[],
    )

    assert result.evidence_count == 0
    assert result.evidence == []
    assert result.excluded_chunks == []


def test_empty_query():

    with pytest.raises(ValueError):
        create_assembler().assemble("", [])


def test_source_metadata_preserved():

    candidate = create_candidate("CHUNK_1", "Board responsibilities.", 1)

    result = create_assembler().assemble(
        query="Test query",
        candidates=[candidate],
    )

    assert result.evidence[0].source_filename == "CBUAE_EN_5996_VER1.pdf"
    assert result.evidence[0].article_number == "2"
    assert result.evidence[0].clause_number == "2.1"