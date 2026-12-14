
# test_hierarchy_builder.py

from src.models.section import StructuralMarker
from src.structure.hierarchy_builder import SectionHierarchyBuilder


def test_hierarchy_builder():

    markers = [

        StructuralMarker(
            document_id="DOC_1",
            source_filename="test.pdf",
            marker_type="ARTICLE",
            number="2",
            title="Credit Risk Governance",
            page_number=4,
            line_number=1,
            original_line="Article (2): Credit Risk Governance"
        ),

        StructuralMarker(
            document_id="DOC_1",
            source_filename="test.pdf",
            marker_type="CLAUSE",
            number="2.1",
            title="Board responsibilities",
            page_number=4,
            line_number=3,
            original_line="2.1 Board responsibilities"
        ),

        StructuralMarker(
            document_id="DOC_1",
            source_filename="test.pdf",
            marker_type="CLAUSE",
            number="2.2",
            title="Senior Management",
            page_number=5,
            line_number=1,
            original_line="2.2 Senior Management"
        ),

        StructuralMarker(
            document_id="DOC_1",
            source_filename="test.pdf",
            marker_type="SUBCLAUSE",
            number="2.2.1",
            title="Management responsibilities",
            page_number=5,
            line_number=3,
            original_line="2.2.1 Management responsibilities"
        ),

        StructuralMarker(
            document_id="DOC_1",
            source_filename="test.pdf",
            marker_type="ARTICLE",
            number="3",
            title="Credit Risk Management Framework",
            page_number=6,
            line_number=1,
            original_line="Article (3): Credit Risk Management Framework"
        )
    ]

    builder = SectionHierarchyBuilder()
    trees = builder.build(markers)

    assert len(trees) == 1

    root = trees[0]

    assert root.node_type == "DOCUMENT"
    assert len(root.children) == 2

    article_2 = root.children[0]

    assert article_2.number == "2"
    assert len(article_2.children) == 2

    clause_22 = article_2.children[1]

    assert clause_22.number == "2.2"
    assert len(clause_22.children) == 1

    assert clause_22.children[0].number == "2.2.1"

    article_3 = root.children[1]

    assert article_3.number == "3"
    assert article_3.page_start == 6