
# test_evidence_selector.py

import pytest

from src.models.retrieval_result import RankedHit
from src.generation.evidence_selector import EvidenceSelector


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


def test_select_evidence():

    candidates = [
        create_candidate("CHUNK_1", "Board responsibilities.", 1),
        create_candidate("CHUNK_2", "Senior management responsibilities.", 2),
        create_candidate("CHUNK_3", "Credit risk framework.", 3),
    ]

    selector = EvidenceSelector(max_evidence=2)
    results = selector.select(candidates)

    assert len(results) == 2
    assert results[0].chunk_id == "CHUNK_1"
    assert results[1].chunk_id == "CHUNK_2"


def test_duplicate_removal():

    candidates = [
        create_candidate("CHUNK_1", "Board responsibilities.", 1),
        create_candidate("CHUNK_1", "Board responsibilities.", 2),
    ]

    results = EvidenceSelector().select(candidates)

    assert len(results) == 1


def test_empty_content_is_rejected():

    candidates = [
        create_candidate("CHUNK_1", "", 1),
        create_candidate("CHUNK_2", "Valid evidence.", 2),
    ]

    results = EvidenceSelector().select(candidates)

    assert len(results) == 1
    assert results[0].chunk_id == "CHUNK_2"


def test_empty_candidates():

    results = EvidenceSelector().select([])

    assert results == []


def test_invalid_limit():

    with pytest.raises(ValueError):
        EvidenceSelector(max_evidence=0)


def test_metadata_preservation():

    candidate = create_candidate("CHUNK_1", "Board responsibilities.", 1)

    results = EvidenceSelector().select([candidate])

    assert results[0].article_number == "2"
    assert results[0].clause_number == "2.1"
    assert results[0].source_pages == [3, 4]
    assert results[0].source_filename == "CBUAE_EN_5996_VER1.pdf"