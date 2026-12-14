
# test_semantic_chunker.py

import pytest

from src.models.chunk import Chunk
from src.chunking.semantic_chunker import SemanticChunker


def create_test_chunk(content: str) -> Chunk:

    return Chunk(
        chunk_id="TEST_ART2_CLAUSE2.1",
        document_id="TEST_DOCUMENT",
        source_filename="test.pdf",
        source_node_id="TEST_NODE",
        article_number="2",
        article_title="Credit Risk Governance",
        clause_number="2.1",
        parent_path=["Article 2", "Clause 2.1"],
        chunk_type="ATOMIC",
        content=content,
        page_start=3,
        page_end=4,
        source_pages=[3, 4],
        chunk_index=0,
        token_count=0
    )


def create_long_content(sentence_count: int = 12) -> str:

    return " ".join(
        f"The institution shall maintain appropriate credit risk controls number {i}."
        for i in range(sentence_count)
    )


def test_small_chunk_remains_unchanged():

    content = "The Board shall approve the credit risk strategy."

    chunk = create_test_chunk(content)

    result = SemanticChunker().create_chunks([chunk])

    assert len(result) == 1
    assert result[0].content == content
    assert result[0].chunk_type == "ATOMIC"


def test_oversized_chunk_is_subdivided():

    chunk = create_test_chunk(create_long_content())

    chunker = SemanticChunker(
        target_tokens=30,
        max_tokens=40,
        overlap_tokens=5
    )

    result = chunker.create_chunks([chunk])

    assert len(result) > 1
    assert all(item.chunk_type == "SEMANTIC" for item in result)


def test_metadata_is_preserved():

    chunk = create_test_chunk(create_long_content())

    result = SemanticChunker(
        target_tokens=30,
        max_tokens=40,
        overlap_tokens=5
    ).create_chunks([chunk])

    for item in result:

        assert item.document_id == chunk.document_id
        assert item.article_number == chunk.article_number
        assert item.article_title == chunk.article_title
        assert item.clause_number == chunk.clause_number
        assert item.source_node_id == chunk.source_node_id
        assert item.source_pages == chunk.source_pages


def test_semantic_chunk_ids_are_unique():

    chunk = create_test_chunk(create_long_content())

    result = SemanticChunker(
        target_tokens=30,
        max_tokens=40,
        overlap_tokens=5
    ).create_chunks([chunk])

    chunk_ids = [item.chunk_id for item in result]

    assert len(chunk_ids) == len(set(chunk_ids))


def test_chunk_indexes_are_sequential():

    chunk = create_test_chunk(create_long_content())

    result = SemanticChunker(
        target_tokens=30,
        max_tokens=40,
        overlap_tokens=5
    ).create_chunks([chunk])

    indexes = [item.chunk_index for item in result]

    assert indexes == list(range(len(result)))


def test_invalid_chunk_configuration():

    with pytest.raises(ValueError):

        SemanticChunker(
            target_tokens=500,
            max_tokens=400
        )


def test_oversized_sentence_is_not_arbitrarily_split():

    content = " ".join(["regulatory"] * 100)

    chunk = create_test_chunk(content)

    result = SemanticChunker(
        target_tokens=20,
        max_tokens=30,
        overlap_tokens=5
    ).create_chunks([chunk])

    assert len(result) == 1
    assert result[0].content == content
    assert result[0].token_count > 30