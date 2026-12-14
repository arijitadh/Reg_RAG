
# test_structural_chunker.py

from src.models.section import SectionNode
from src.chunking.structural_chunker import StructuralChunker


def create_test_hierarchy():

    # Document root.
    root = SectionNode(
        node_id="TEST_ROOT",
        document_id="TEST_DOCUMENT",
        node_type="DOCUMENT",
        title="Test Regulation"
    )

    # Article 2.
    article = SectionNode(
        node_id="TEST_ARTICLE_2",
        document_id="TEST_DOCUMENT",
        node_type="ARTICLE",
        number="2",
        title="Credit Risk Governance",
        direct_content="This article establishes credit risk governance requirements.",
        content="This article establishes credit risk governance requirements.",
        page_start=3,
        page_end=4,
        source_pages=[3, 4]
    )

    # Clause 2.1.
    clause_21 = SectionNode(
        node_id="TEST_CLAUSE_2_1",
        document_id="TEST_DOCUMENT",
        node_type="CLAUSE",
        number="2.1",
        title="Board Responsibilities",
        parent_id="TEST_ARTICLE_2",
        parent_path=["2"],
        direct_content="The Board shall approve the credit risk strategy.",
        content="The Board shall approve the credit risk strategy.",
        page_start=3,
        page_end=3,
        source_pages=[3]
    )

    # Clause 2.2.
    clause_22 = SectionNode(
        node_id="TEST_CLAUSE_2_2",
        document_id="TEST_DOCUMENT",
        node_type="CLAUSE",
        number="2.2",
        title="Management Responsibilities",
        parent_id="TEST_ARTICLE_2",
        parent_path=["2"],
        direct_content="Senior Management shall implement the approved strategy.",
        content="Senior Management shall implement the approved strategy.",
        page_start=4,
        page_end=4,
        source_pages=[4]
    )

    # Attach clauses to Article 2.
    article.children = [clause_21, clause_22]

    # Attach Article 2 to document root.
    root.children = [article]

    return root


def test_structural_chunk_creation():

    root = create_test_hierarchy()

    chunker = StructuralChunker()

    chunks = chunker.create_chunks([root])

    # Article and its two clauses should produce three chunks.
    assert len(chunks) == 3


def test_article_context_preserved():

    root = create_test_hierarchy()

    chunks = StructuralChunker().create_chunks([root])

    clause_chunk = next(
        chunk for chunk in chunks
        if chunk.clause_number == "2.1"
    )

    assert clause_chunk.article_number == "2"
    assert clause_chunk.article_title == "Credit Risk Governance"


def test_clause_content_preserved():

    root = create_test_hierarchy()

    chunks = StructuralChunker().create_chunks([root])

    clause_chunk = next(
        chunk for chunk in chunks
        if chunk.clause_number == "2.1"
    )

    assert clause_chunk.content == (
        "The Board shall approve the credit risk strategy."
    )


def test_parent_content_not_duplicated():

    root = create_test_hierarchy()

    chunks = StructuralChunker().create_chunks([root])

    article_chunk = next(
        chunk for chunk in chunks
        if chunk.source_node_id == "TEST_ARTICLE_2"
    )

    # Article chunk should contain only its direct content.
    assert "Board shall approve" not in article_chunk.content
    assert "Senior Management" not in article_chunk.content


def test_page_provenance_preserved():

    root = create_test_hierarchy()

    chunks = StructuralChunker().create_chunks([root])

    article_chunk = next(
        chunk for chunk in chunks
        if chunk.source_node_id == "TEST_ARTICLE_2"
    )

    clause_chunk = next(
        chunk for chunk in chunks
        if chunk.clause_number == "2.1"
    )

    assert article_chunk.source_pages == [3, 4]
    assert clause_chunk.source_pages == [3]


def test_empty_nodes_do_not_generate_chunks():

    root = SectionNode(
        node_id="EMPTY_ROOT",
        document_id="EMPTY_DOCUMENT",
        node_type="DOCUMENT"
    )

    article = SectionNode(
        node_id="EMPTY_ARTICLE",
        document_id="EMPTY_DOCUMENT",
        node_type="ARTICLE",
        number="1",
        title="Empty Article"
    )

    root.children.append(article)

    chunks = StructuralChunker().create_chunks([root])

    assert len(chunks) == 0


def test_chunk_indexes_are_sequential():

    root = create_test_hierarchy()

    chunks = StructuralChunker().create_chunks([root])

    indexes = [chunk.chunk_index for chunk in chunks]

    assert indexes == [0, 1, 2]