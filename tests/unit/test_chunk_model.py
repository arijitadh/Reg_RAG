
# test_chunk_model.py

import pytest
from pydantic import ValidationError

from src.models.chunk import Chunk


def test_valid_chunk_creation():

    chunk = Chunk(
        chunk_id="TEST_ART2_CLAUSE2.1",
        document_id="TEST_DOCUMENT",
        source_filename="test.pdf",
        article_number="2",
        article_title="Credit Risk Governance",
        clause_number="2.1",
        chunk_type="ATOMIC",
        content="The Board shall approve the credit risk strategy.",
        page_start=3,
        page_end=3,
        source_pages=[3],
        chunk_index=0,
        token_count=10
    )

    assert chunk.chunk_id == "TEST_ART2_CLAUSE2.1"
    assert chunk.chunk_type == "ATOMIC"
    assert chunk.article_number == "2"
    assert chunk.token_count == 10


def test_invalid_chunk_type():

    with pytest.raises(ValidationError):

        Chunk(
            chunk_id="TEST_CHUNK",
            document_id="TEST_DOCUMENT",
            source_filename="test.pdf",
            chunk_type="INVALID",
            content="Test content",
            chunk_index=0,
            token_count=10
        )


def test_negative_token_count():

    with pytest.raises(ValidationError):

        Chunk(
            chunk_id="TEST_CHUNK",
            document_id="TEST_DOCUMENT",
            source_filename="test.pdf",
            chunk_type="ATOMIC",
            content="Test content",
            chunk_index=0,
            token_count=-1
        )


def test_default_metadata():

    chunk = Chunk(
        chunk_id="TEST_CHUNK",
        document_id="TEST_DOCUMENT",
        source_filename="test.pdf",
        chunk_type="ATOMIC",
        content="Test content",
        chunk_index=0,
        token_count=5
    )

    assert chunk.parent_path == []
    assert chunk.source_pages == []
    assert chunk.source_node_ids == []
    assert chunk.chunking_version == "1.0.0"

