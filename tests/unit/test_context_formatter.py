
# test_context_formatter.py

from src.models.context import ContextEvidence
from src.generation.context_formatter import ContextFormatter


def create_evidence():

    return ContextEvidence(
        evidence_id="EVIDENCE_001",
        chunk_id="CHUNK_001",
        content="The Board must regularly review the Credit Risk Management Strategy.",
        source_filename="CBUAE_EN_5996_VER1.pdf",
        document_id="CBUAE_EN_5996_VER1",
        article_number="2",
        article_title="Board of Directors",
        clause_number="2.1",
        source_pages=[3],
        rerank_rank=1,
        rerank_score=7.59,
    )


def test_format_evidence():

    formatter = ContextFormatter()
    result = formatter.format([create_evidence()])

    assert "REGULATORY EVIDENCE" in result
    assert "EVIDENCE_001" in result
    assert "CBUAE_EN_5996_VER1.pdf" in result
    assert "Clause: 2.1" in result
    assert "Page(s): 3" in result


def test_original_content_preserved():

    evidence = create_evidence()
    result = ContextFormatter().format([evidence])

    assert evidence.content in result


def test_multiple_evidence():

    first = create_evidence()

    second = create_evidence()
    second.evidence_id = "EVIDENCE_002"
    second.chunk_id = "CHUNK_002"
    second.clause_number = "2.14"

    result = ContextFormatter().format([first, second])

    assert "EVIDENCE_001" in result
    assert "EVIDENCE_002" in result
    assert "Clause: 2.14" in result


def test_missing_metadata():

    evidence = ContextEvidence(
        evidence_id="EVIDENCE_003",
        chunk_id="CHUNK_003",
        content="Regulatory evidence.",
        source_filename="CBUAE_TEST.pdf",
    )

    result = ContextFormatter().format([evidence])

    assert "Article: Not specified" in result
    assert "Clause: Not specified" in result
    assert "Page(s): Not specified" in result


def test_empty_evidence():

    result = ContextFormatter().format([])

    assert result == "NO REGULATORY EVIDENCE AVAILABLE."


def test_page_range_fallback():

    evidence = create_evidence()
    evidence.source_pages = []
    evidence.page_start = 3
    evidence.page_end = 5

    result = ContextFormatter().format([evidence])

    assert "Page(s): 3-5" in result