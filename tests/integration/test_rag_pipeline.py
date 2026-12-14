
# test_rag_pipeline.py

import pytest
from unittest.mock import Mock

from src.application.rag_pipeline import RAGPipeline


@pytest.fixture
def pipeline():

    hybrid = Mock()
    reranker = Mock()
    assembler = Mock()
    generator = Mock()
    citation_builder = Mock()

    context = Mock()
    context.evidence_count = 2

    hybrid.search.return_value = ["candidate_1", "candidate_2"]
    reranker.rerank.return_value = ["ranked_1", "ranked_2"]
    assembler.assemble.return_value = context

    generator.generate.return_value = {
        "answer": "The Board oversees credit risk [EVIDENCE_001].",
        "status": "GENERATED",
        "model": "llama3.2:1b",
        "prompt_tokens": 100,
        "completion_tokens": 50
    }

    citation_builder.build.return_value = {
        "citations": [{"evidence_id": "EVIDENCE_001"}],
        "unknown_evidence_ids": [],
        "uncited_evidence_ids": ["EVIDENCE_002"],
        "warnings": []
    }

    return RAGPipeline(
        hybrid,
        reranker,
        assembler,
        generator,
        citation_builder
    )


def test_pipeline_execution(pipeline):

    result = pipeline.run("What are the Board's responsibilities?")

    assert result["status"] == "GENERATED"
    assert result["evidence_count"] == 2
    assert result["retrieved_count"] == 2
    assert result["reranked_count"] == 2


def test_pipeline_citations(pipeline):

    result = pipeline.run("What are the Board's responsibilities?")

    assert len(result["citations"]) == 1
    assert result["citations"][0]["evidence_id"] == "EVIDENCE_001"


def test_pipeline_generation_metrics(pipeline):

    result = pipeline.run("Explain credit risk governance.")

    assert result["model"] == "llama3.2:1b"
    assert result["generation_metrics"]["prompt_tokens"] == 100
    assert result["generation_metrics"]["completion_tokens"] == 50


def test_pipeline_timing_metrics(pipeline):

    result = pipeline.run("Explain credit risk governance.")

    assert "retrieval_ms" in result["timings"]
    assert "reranking_ms" in result["timings"]
    assert "context_assembly_ms" in result["timings"]
    assert "generation_ms" in result["timings"]
    assert "citation_ms" in result["timings"]
    assert "total_ms" in result["timings"]


def test_empty_query_rejected(pipeline):

    with pytest.raises(ValueError):
        pipeline.run("")


def test_document_filter_passed_to_retriever(pipeline):

    pipeline.run("Explain credit risk.", document_id="doc_5996")

    pipeline.hybrid_retriever.search.assert_called_once_with(
        query="Explain credit risk.",
        document_id="doc_5996"
    )