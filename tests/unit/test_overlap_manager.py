
# test_overlap_manager.py

from src.models.chunk import Chunk
from src.chunking.overlap_manager import OverlapManager


def create_semantic_chunk(
    chunk_id: str,
    content: str,
    index: int,
    source_node_id: str = "NODE_2.1",
    article_number: str = "2",
    document_id: str = "TEST_DOCUMENT"
) -> Chunk:

    return Chunk(
        chunk_id=chunk_id,
        document_id=document_id,
        source_filename="test.pdf",
        source_node_id=source_node_id,
        source_node_ids=[source_node_id],
        article_number=article_number,
        article_title="Credit Risk Governance",
        clause_number="2.1",
        parent_path=["Article 2", "Clause 2.1"],
        chunk_type="SEMANTIC",
        content=content,
        page_start=3,
        page_end=3,
        source_pages=[3],
        chunk_index=index,
        token_count=len(content.split())
    )


def test_disabled_overlap_returns_original_chunks():

    chunks = [
        create_semantic_chunk("CHUNK_1", "First sentence.", 0)
    ]

    result = OverlapManager(enabled=False).apply_overlap(chunks)

    assert result is chunks


def test_overlap_is_added_between_semantic_chunks():

    chunks = [
        create_semantic_chunk(
            "CHUNK_1",
            "The institution shall establish appropriate credit risk controls. The Board shall approve the framework.",
            0
        ),
        create_semantic_chunk(
            "CHUNK_2",
            "The framework must be reviewed annually.",
            1
        )
    ]

    result = OverlapManager(
        overlap_tokens=15,
        enabled=True
    ).apply_overlap(chunks)

    assert result[1].overlap_content != ""
    assert result[1].previous_chunk_id == "CHUNK_1"


def test_overlap_does_not_change_original_content():

    chunks = [
        create_semantic_chunk("CHUNK_1", "First sentence.", 0),
        create_semantic_chunk("CHUNK_2", "Second sentence.", 1)
    ]

    original_content = chunks[1].content

    result = OverlapManager(
        overlap_tokens=10,
        enabled=True
    ).apply_overlap(chunks)

    assert result[1].content == original_content


def test_different_articles_do_not_receive_overlap():

    chunks = [
        create_semantic_chunk(
            "CHUNK_1",
            "First article content.",
            0,
            article_number="2"
        ),
        create_semantic_chunk(
            "CHUNK_2",
            "Second article content.",
            1,
            article_number="3"
        )
    ]

    result = OverlapManager(
        overlap_tokens=10,
        enabled=True
    ).apply_overlap(chunks)

    assert result[1].overlap_content == ""


def test_different_nodes_do_not_receive_overlap():

    chunks = [
        create_semantic_chunk(
            "CHUNK_1",
            "First provision.",
            0,
            source_node_id="NODE_2.1"
        ),
        create_semantic_chunk(
            "CHUNK_2",
            "Second provision.",
            1,
            source_node_id="NODE_2.2"
        )
    ]

    result = OverlapManager(
        overlap_tokens=10,
        enabled=True
    ).apply_overlap(chunks)

    assert result[1].overlap_content == ""


def test_original_chunks_are_not_modified():

    chunks = [
        create_semantic_chunk("CHUNK_1", "First sentence.", 0),
        create_semantic_chunk("CHUNK_2", "Second sentence.", 1)
    ]

    result = OverlapManager(
        overlap_tokens=10,
        enabled=True
    ).apply_overlap(chunks)

    assert result is not chunks
    assert chunks[1].overlap_content == ""
    assert result[1].overlap_content != ""


def test_next_chunk_reference_is_preserved():

    chunks = [
        create_semantic_chunk("CHUNK_1", "First sentence.", 0),
        create_semantic_chunk("CHUNK_2", "Second sentence.", 1)
    ]

    result = OverlapManager(
        enabled=True,
        overlap_tokens=10
    ).apply_overlap(chunks)

    assert result[0].next_chunk_id == "CHUNK_2"
    assert result[1].previous_chunk_id == "CHUNK_1"


def test_invalid_overlap_configuration():

    try:
        OverlapManager(overlap_tokens=-1)
        assert False, "Expected ValueError"
    except ValueError:
        assert True