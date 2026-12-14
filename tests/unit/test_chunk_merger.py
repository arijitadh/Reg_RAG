
# test_chunk_merger.py

import pytest

from src.models.chunk import Chunk
from src.chunking.chunk_merger import ChunkMerger


def create_chunk(
    clause_number: str,
    content: str,
    token_count: int,
    article_number: str = "2",
    parent_path: list[str] | None = None,
    chunk_type: str = "ATOMIC",
    document_id: str = "TEST_DOCUMENT",
    page: int = 3
) -> Chunk:

    return Chunk(
        chunk_id=f"TEST_{clause_number}",
        document_id=document_id,
        source_filename="test.pdf",
        source_node_id=f"NODE_{clause_number}",
        source_node_ids=[f"NODE_{clause_number}"],
        article_number=article_number,
        article_title="Credit Risk Governance",
        clause_number=clause_number,
        parent_path=parent_path or ["Article 2"],
        chunk_type=chunk_type,
        content=content,
        page_start=page,
        page_end=page,
        source_pages=[page],
        chunk_index=0,
        token_count=token_count
    )


def test_consecutive_short_clauses_are_merged():

    chunks = [
        create_chunk("2.1", "Board responsibilities.", 40),
        create_chunk("2.2", "Management responsibilities.", 45)
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    assert len(result) == 1
    assert result[0].chunk_type == "COMPOSITE"
    assert "Clause 2.1" in result[0].content
    assert "Clause 2.2" in result[0].content


def test_non_consecutive_clauses_are_not_merged():

    chunks = [
        create_chunk("2.1", "First provision.", 40),
        create_chunk("2.3", "Third provision.", 40)
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    assert len(result) == 2


def test_different_articles_are_not_merged():

    chunks = [
        create_chunk("2.1", "First provision.", 40, article_number="2"),
        create_chunk("3.1", "Second provision.", 40, article_number="3")
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    assert len(result) == 2


# test_chunk_merger.py

def test_different_parents_are_not_merged():

    chunks = [
        create_chunk(
            "2.3.1",
            "First provision.",
            40,
            parent_path=[
                "Article 2",
                "Clause 2.3",
                "Subclause 2.3.1"
            ]
        ),
        create_chunk(
            "2.3.2",
            "Second provision.",
            40,
            parent_path=[
                "Article 2",
                "Clause 2.4",
                "Subclause 2.3.2"
            ]
        )
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    assert len(result) == 2

'''    

def test_different_parents_are_not_merged():

    chunks = [
        create_chunk("2.3.1", "First provision.", 40, parent_path=["Article 2", "Clause 2.3"]),
        create_chunk("2.3.2", "Second provision.", 40, parent_path=["Article 2", "Clause 2.4"])
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    assert len(result) == 2

'''

def test_large_chunks_are_not_merged():

    chunks = [
        create_chunk("2.1", "First provision.", 120),
        create_chunk("2.2", "Second provision.", 130)
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    assert len(result) == 2


def test_composite_chunk_preserves_provenance():

    chunks = [
        create_chunk("2.1", "First provision.", 40, page=3),
        create_chunk("2.2", "Second provision.", 40, page=4)
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    merged = result[0]

    assert merged.source_pages == [3, 4]
    assert merged.page_start == 3
    assert merged.page_end == 4
    assert merged.source_node_ids == ["NODE_2.1", "NODE_2.2"]


def test_chunk_indexes_are_sequential():

    chunks = [
        create_chunk("2.1", "First provision.", 40),
        create_chunk("2.2", "Second provision.", 40),
        create_chunk("2.3", "Third provision.", 120)
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    indexes = [chunk.chunk_index for chunk in result]

    assert indexes == list(range(len(result)))


def test_semantic_chunks_are_not_merged():

    chunks = [
        create_chunk("2.1", "First provision.", 40, chunk_type="SEMANTIC"),
        create_chunk("2.2", "Second provision.", 40)
    ]

    result = ChunkMerger(min_tokens=100).merge_chunks(chunks)

    assert len(result) == 2


def test_invalid_configuration():

    with pytest.raises(ValueError):

        ChunkMerger(min_tokens=500, max_tokens=400)