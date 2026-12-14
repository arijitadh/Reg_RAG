
# test_content_assembler.py

from src.models.document import PageRecord
from src.models.section import StructuralMarker, SectionNode
from src.structure.content_assembler import SectionContentAssembler


def create_page(text: str) -> PageRecord:
    return PageRecord(
        document_id="DOC001",
        source_filename="regulation.pdf",
        source_sha256="abc123",
        page_number=1,
        raw_text=text,
        extraction_method="pymupdf"
    )


def create_marker(
    marker_type: str,
    number: str,
    line_number: int
) -> StructuralMarker:
    return StructuralMarker(
        document_id="DOC001",
        source_filename="regulation.pdf",
        marker_type=marker_type,
        number=number,
        title=f"Title {number}",
        page_number=1,
        line_number=line_number,
        original_line=f"{marker_type} {number}"
    )


def test_first_line_after_heading_is_not_skipped():

    page = create_page(
        "Preliminary text\n"
        "Article 1: Scope\n"
        "First content line\n"
        "Second content line\n"
        "Article 2: Definitions\n"
        "Definitions content"
    )

    article1 = SectionNode(
        node_id="ARTICLE_1",
        document_id="DOC001",
        node_type="ARTICLE",
        number="1",
        page_start=1,
        line_start=2
    )

    article2 = SectionNode(
        node_id="ARTICLE_2",
        document_id="DOC001",
        node_type="ARTICLE",
        number="2",
        page_start=1,
        line_start=5
    )

    root = SectionNode(
        node_id="ROOT",
        document_id="DOC001",
        node_type="DOCUMENT",
        children=[article1, article2]
    )

    markers = [
        create_marker("ARTICLE", "1", 2),
        create_marker("ARTICLE", "2", 5)
    ]

    SectionContentAssembler().assemble(
        [page], markers, [root]
    )

    assert article1.direct_content == (
        "First content line\nSecond content line"
    )


def test_parent_content_excludes_child_content():

    page = create_page(
        "Article 1: Scope\n"
        "Article introductory text\n"
        "1.1 First clause\n"
        "Clause one content\n"
        "1.2 Second clause\n"
        "Clause two content\n"
        "Article 2: Definitions\n"
        "Definitions content"
    )

    clause1 = SectionNode(
        node_id="CLAUSE_1_1",
        document_id="DOC001",
        node_type="CLAUSE",
        number="1.1",
        parent_id="ARTICLE_1",
        page_start=1,
        line_start=3
    )

    clause2 = SectionNode(
        node_id="CLAUSE_1_2",
        document_id="DOC001",
        node_type="CLAUSE",
        number="1.2",
        parent_id="ARTICLE_1",
        page_start=1,
        line_start=5
    )

    article1 = SectionNode(
        node_id="ARTICLE_1",
        document_id="DOC001",
        node_type="ARTICLE",
        number="1",
        page_start=1,
        line_start=1,
        children=[clause1, clause2]
    )

    article2 = SectionNode(
        node_id="ARTICLE_2",
        document_id="DOC001",
        node_type="ARTICLE",
        number="2",
        page_start=1,
        line_start=7
    )

    root = SectionNode(
        node_id="ROOT",
        document_id="DOC001",
        node_type="DOCUMENT",
        children=[article1, article2]
    )

    markers = [
        create_marker("ARTICLE", "1", 1),
        create_marker("CLAUSE", "1.1", 3),
        create_marker("CLAUSE", "1.2", 5),
        create_marker("ARTICLE", "2", 7)
    ]

    SectionContentAssembler().assemble(
        [page], markers, [root]
    )

    assert article1.direct_content == "Article introductory text"

    assert clause1.direct_content == "Clause one content"
    assert clause2.direct_content == "Clause two content"

    assert "Article introductory text" in article1.content
    assert "Clause one content" in article1.content
    assert "Clause two content" in article1.content

    assert article1.content.count("Clause one content") == 1
    assert article1.content.count("Clause two content") == 1


def test_page_provenance_is_recorded():

    page = create_page(
        "Article 1: Scope\n"
        "Regulatory content\n"
        "Article 2: Definitions\n"
        "Definitions"
    )

    article1 = SectionNode(
        node_id="ARTICLE_1",
        document_id="DOC001",
        node_type="ARTICLE",
        number="1",
        page_start=1,
        line_start=1
    )

    article2 = SectionNode(
        node_id="ARTICLE_2",
        document_id="DOC001",
        node_type="ARTICLE",
        number="2",
        page_start=1,
        line_start=3
    )

    root = SectionNode(
        node_id="ROOT",
        document_id="DOC001",
        node_type="DOCUMENT",
        children=[article1, article2]
    )

    markers = [
        create_marker("ARTICLE", "1", 1),
        create_marker("ARTICLE", "2", 3)
    ]

    SectionContentAssembler().assemble(
        [page], markers, [root]
    )

    assert article1.source_pages == [1]
    assert article1.page_start == 1
    assert article1.page_end == 1


