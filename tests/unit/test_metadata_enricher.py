
# test_metadata_enricher.py

from src.models.chunk import Chunk
from src.models.section import StructuralMarker
from src.chunking.metadata_enricher import MetadataEnricher


def create_marker(
    marker_type: str,
    number: str,
    page: int,
    line: int,
    filename: str = "test.pdf"
) -> StructuralMarker:

    return StructuralMarker(
        document_id="TEST_DOCUMENT",
        source_filename=filename,
        marker_type=marker_type,
        number=number,
        title=f"Test {marker_type}",
        page_number=page,
        line_number=line,
        original_line=f"{marker_type} {number}"
    )


def create_chunk(
    chunk_id: str,
    node_ids: list[str],
    chunk_type: str = "ATOMIC"
) -> Chunk:

    return Chunk(
        chunk_id=chunk_id,
        document_id="TEST_DOCUMENT",
        source_filename="TEST_DOCUMENT",
        source_node_id=node_ids[0] if len(node_ids) == 1 else None,
        source_node_ids=node_ids,
        article_number="2",
        article_title="Credit Risk Governance",
        clause_number="2.1" if chunk_type == "ATOMIC" else None,
        clause_numbers=[],
        parent_path=["Article 2"],
        chunk_type=chunk_type,
        content="Test regulatory content.",
        page_start=3,
        page_end=3,
        source_pages=[3],
        chunk_index=0,
        token_count=10
    )


def test_source_filename_is_enriched():

    marker = create_marker("CLAUSE", "2.1", 3, 10)

    node_id = "TEST_DOCUMENT_CLAUSE_2.1_P3_L10"

    chunk = create_chunk("TEST_CHUNK", [node_id])

    result = MetadataEnricher().enrich([chunk], [marker])

    assert result[0].source_filename == "test.pdf"


def test_clause_number_is_enriched():

    marker = create_marker("CLAUSE", "2.1", 3, 10)

    node_id = "TEST_DOCUMENT_CLAUSE_2.1_P3_L10"

    chunk = create_chunk("TEST_CHUNK", [node_id])

    result = MetadataEnricher().enrich([chunk], [marker])

    assert result[0].clause_number == "2.1"
    assert result[0].clause_numbers == ["2.1"]


def test_composite_clause_numbers_are_enriched():

    markers = [
        create_marker("CLAUSE", "2.1", 3, 10),
        create_marker("CLAUSE", "2.2", 3, 15)
    ]

    node_ids = [
        "TEST_DOCUMENT_CLAUSE_2.1_P3_L10",
        "TEST_DOCUMENT_CLAUSE_2.2_P3_L15"
    ]

    chunk = create_chunk(
        "TEST_COMPOSITE",
        node_ids,
        chunk_type="COMPOSITE"
    )

    result = MetadataEnricher().enrich([chunk], markers)

    assert result[0].clause_numbers == ["2.1", "2.2"]
    assert result[0].clause_number is None


def test_page_provenance_is_preserved():

    marker = create_marker("CLAUSE", "2.1", 4, 10)

    node_id = "TEST_DOCUMENT_CLAUSE_2.1_P4_L10"

    chunk = create_chunk("TEST_CHUNK", [node_id])

    result = MetadataEnricher().enrich([chunk], [marker])

    assert result[0].source_pages == [3, 4]
    assert result[0].page_start == 3
    assert result[0].page_end == 4


def test_missing_marker_does_not_crash():

    chunk = create_chunk(
        "TEST_CHUNK",
        ["UNKNOWN_NODE"]
    )

    result = MetadataEnricher().enrich([chunk], [])

    assert len(result) == 1


def test_original_chunk_is_not_modified():

    marker = create_marker("CLAUSE", "2.1", 3, 10)

    node_id = "TEST_DOCUMENT_CLAUSE_2.1_P3_L10"

    chunk = create_chunk("TEST_CHUNK", [node_id])

    original_filename = chunk.source_filename

    result = MetadataEnricher().enrich([chunk], [marker])

    assert chunk.source_filename == original_filename
    assert result[0].source_filename == "test.pdf"
    assert result[0] is not chunk