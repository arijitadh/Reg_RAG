
# test_context_model.py

from src.models.context import ContextEvidence, AssembledContext


def test_context_models():

    evidence = ContextEvidence(
        evidence_id="EVIDENCE_001",
        chunk_id="CHUNK_001",
        content="The Board must regularly review the Credit Risk Management Strategy.",
        source_filename="CBUAE_EN_5996_VER1.pdf",
        document_id="CBUAE_EN_5996_VER1",
        article_number="2",
        clause_number="2.1",
        source_pages=[3],
        rerank_rank=1,
        rerank_score=7.59,
        estimated_tokens=25,
    )

    context = AssembledContext(
        query="What are the Board's responsibilities?",
        evidence=[evidence],
        evidence_count=1,
        estimated_tokens=25,
        token_budget=2500,
    )

    assert context.evidence_count == 1
    assert context.evidence[0].clause_number == "2.1"
    assert context.evidence[0].source_pages == [3]

    print("Context model tests passed.")


if __name__ == "__main__":
    test_context_models()