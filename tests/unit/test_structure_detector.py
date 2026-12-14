
# test_structure_detector.py

from src.models.document import PageRecord
from src.structure.structure_detector import StructureDetector


def test_structure_detection():

    sample_text = """
Article (1): Definitions

1.1 Bank: Any juridical person licensed under the Central Bank Law.

1.2 Board: The LFI's board of directors.

1.3 CCO: The Chief Credit Officer of an LFI.

Article (2): Credit Risk Governance

2.1 The Board shall establish appropriate governance arrangements.
"""

    page = PageRecord(
        document_id="TEST_DOCUMENT",
        source_filename="test.pdf",
        source_sha256="TEST_HASH",
        page_number=4,
        raw_text=sample_text,
        extraction_method="test",
        extraction_quality="GOOD"
    )

    detector = StructureDetector()
    markers = detector.detect([page])

    for marker in markers:
        print(
            marker.marker_type,
            marker.number,
            marker.title,
            marker.page_number
        )

    # test_structure_detector.py
    assert len(markers) == 6
    assert markers[0].marker_type == "ARTICLE"
    assert markers[0].number == "1"
    assert markers[1].marker_type == "CLAUSE"
    assert markers[1].number == "1.1"
    assert markers[-1].marker_type == "CLAUSE"
    assert markers[-1].number == "2.1"