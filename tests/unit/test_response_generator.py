
# test_response_generator.py

import pytest

from src.models.context import ContextEvidence, AssembledContext
from src.generation.response_generator import ResponseGenerator


class MockOllamaClient:
    """Simulates Ollama responses without invoking the actual model."""

    model_name = "llama3.2:1b"

    def __init__(self):
        self.received_messages = None

    def chat(self, messages):

        self.received_messages = messages

        return {
            "content": "The Board must oversee credit risk management. [EVIDENCE_001]",
            "model": "llama3.2:1b",
            "duration_ms": 1250,
            "prompt_tokens": 300,
            "completion_tokens": 35,
        }


def create_context():

    evidence = ContextEvidence(
        evidence_id="EVIDENCE_001",
        chunk_id="CHUNK_001",
        content="The Board must regularly review the Credit Risk Management Strategy.",
        source_filename="CBUAE_EN_5996_VER1.pdf",
        document_id="CBUAE_EN_5996_VER1",
        article_number="2",
        clause_number="2.1",
        source_pages=[3],
    )

    return AssembledContext(
        query="What are the Board's responsibilities?",
        evidence=[evidence],
        formatted_context=(
            "REGULATORY EVIDENCE\n"
            "[EVIDENCE_001]\n"
            "Source: CBUAE_EN_5996_VER1.pdf\n"
            "Article: 2\n"
            "Clause: 2.1\n"
            "Page(s): 3\n"
            "Content:\n"
            "The Board must regularly review the Credit Risk Management Strategy."
        ),
        evidence_count=1,
    )


def test_response_generation():

    client = MockOllamaClient()
    generator = ResponseGenerator(client)

    result = generator.generate(create_context())

    assert result["status"] == "GENERATED"
    assert result["model"] == "llama3.2:1b"
    assert result["evidence_ids"] == ["EVIDENCE_001"]
    assert "Board" in result["answer"]


def test_system_prompt_included():

    client = MockOllamaClient()
    generator = ResponseGenerator(client)

    generator.generate(create_context())

    messages = client.received_messages

    assert messages[0]["role"] == "system"
    assert "regulatory evidence" in messages[0]["content"].lower()


def test_user_question_included():

    client = MockOllamaClient()
    generator = ResponseGenerator(client)

    generator.generate(create_context())

    messages = client.received_messages

    assert "What are the Board's responsibilities?" in messages[1]["content"]


def test_empty_evidence():

    client = MockOllamaClient()
    generator = ResponseGenerator(client)

    context = AssembledContext(
        query="What are the Board's responsibilities?",
        evidence=[],
        formatted_context="",
        evidence_count=0,
    )

    result = generator.generate(context)

    assert result["status"] == "INSUFFICIENT_EVIDENCE"
    assert result["evidence_ids"] == []
    assert client.received_messages is None


def test_empty_query():

    client = MockOllamaClient()
    generator = ResponseGenerator(client)

    context = AssembledContext(
        query="",
        evidence=[],
    )

    with pytest.raises(ValueError):
        generator.generate(context)


def test_generation_metrics():

    client = MockOllamaClient()
    generator = ResponseGenerator(client)

    result = generator.generate(create_context())

    assert result["duration_ms"] == 1250
    assert result["prompt_tokens"] == 300
    assert result["completion_tokens"] == 35