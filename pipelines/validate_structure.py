
# validate_structure.py

import json
import logging
from collections import Counter
from pathlib import Path

from config.paths import EXTRACTED_DIR, STRUCTURED_DIR, create_directories
from src.models.document import PageRecord
from src.structure.structure_detector import StructureDetector
from src.structure.hierarchy_builder import SectionHierarchyBuilder

logger = logging.getLogger(__name__)


def load_pdf_pages() -> dict[str, list[PageRecord]]:
    """Load PDF-derived page records, grouped by document."""

    documents = {}

    for file_path in EXTRACTED_DIR.glob("*_pdf.jsonl"):

        pages = []

        with file_path.open("r", encoding="utf-8") as file:

            for line in file:
                if line.strip():
                    pages.append(PageRecord.model_validate_json(line))

        if pages:
            document_id = pages[0].document_id

            # Confirm that all records belong to the same document.
            if any(page.document_id != document_id for page in pages):
                raise ValueError(
                    f"Mixed document IDs found in {file_path.name}"
                )

            documents[document_id] = pages

            logger.info(
                "Loaded %s PDF pages for %s",
                len(pages),
                document_id
            )

    return documents


def validate_document(
    document_id: str,
    pages: list[PageRecord],
    markers
) -> dict:
    """Validate numbering, provenance and marker consistency."""

    errors = []
    warnings = []

    valid_pages = {
        page.page_number
        for page in pages
        if page.page_number is not None
    }

    # Check that page numbers are continuous.
    expected_pages = set(range(1, len(valid_pages) + 1))

    if valid_pages != expected_pages:
        errors.append("PDF page numbering is incomplete or inconsistent.")

    # Check marker provenance.
    for marker in markers:

        if marker.document_id != document_id:
            errors.append(
                f"Document boundary violation: {marker.document_id}"
            )

        if marker.page_number not in valid_pages:
            errors.append(
                f"Invalid page provenance: {marker.number}, "
                f"page {marker.page_number}"
            )

    # Identify duplicate markers on the same page.
    marker_keys = [
        (
            marker.marker_type,
            marker.number,
            marker.page_number
        )
        for marker in markers
    ]

    duplicates = [
        key for key, count in Counter(marker_keys).items()
        if count > 1
    ]

    if duplicates:
        warnings.append(f"Duplicate markers detected: {duplicates}")

    # Check article numbering.
    articles = [
        marker for marker in markers
        if marker.marker_type == "ARTICLE"
    ]

    article_numbers = [
        int(marker.number)
        for marker in articles
        if marker.number and marker.number.isdigit()
    ]

    if article_numbers:
        expected_numbers = list(range(1, max(article_numbers) + 1))

        if article_numbers != expected_numbers:
            warnings.append(
                "Article numbering contains gaps, repetitions or "
                "out-of-order entries."
            )

    return {
        "document_id": document_id,
        "pdf_page_count": len(valid_pages),
        "marker_count": len(markers),
        "article_count": len(articles),
        "clause_count": sum(
            marker.marker_type == "CLAUSE" for marker in markers
        ),
        "subclause_count": sum(
            marker.marker_type == "SUBCLAUSE" for marker in markers
        ),
        "duplicate_markers": [str(item) for item in duplicates],
        "errors": errors,
        "warnings": warnings,
        "status": "PASS" if not errors else "FAIL"
    }


def main():

    create_directories()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    detector = StructureDetector()
    hierarchy_builder = SectionHierarchyBuilder()

    documents = load_pdf_pages()

    if not documents:
        raise FileNotFoundError(
            f"No PDF JSONL files found in {EXTRACTED_DIR}"
        )

    validation_reports = []

    for document_id, pages in documents.items():

        logger.info("Validating document: %s", document_id)

        # Step 1: Detect regulatory structure.
        markers = detector.detect(pages)

        # Step 2: Validate detected markers.
        report = validate_document(
            document_id=document_id,
            pages=pages,
            markers=markers
        )

        # Step 3: Build document hierarchy.
        hierarchy = hierarchy_builder.build(markers)

        # Step 4: Save detected markers.
        marker_path = STRUCTURED_DIR / f"{document_id}_markers.jsonl"

        with marker_path.open("w", encoding="utf-8") as file:
            for marker in markers:
                file.write(
                    marker.model_dump_json() + "\n"
                )

        # Step 5: Save hierarchy.
        hierarchy_path = STRUCTURED_DIR / f"{document_id}_hierarchy.json"

        with hierarchy_path.open("w", encoding="utf-8") as file:
            json.dump(
                [node.model_dump(mode="json") for node in hierarchy],
                file,
                indent=2,
                ensure_ascii=False
            )

        # Step 6: Save validation report.
        report_path = STRUCTURED_DIR / f"{document_id}_validation.json"

        with report_path.open("w", encoding="utf-8") as file:
            json.dump(
                report,
                file,
                indent=2,
                ensure_ascii=False
            )

        validation_reports.append(report)

        logger.info(
            "%s | Markers: %s | Articles: %s | Status: %s",
            document_id,
            report["marker_count"],
            report["article_count"],
            report["status"]
        )

    # Save consolidated report.
    consolidated_path = STRUCTURED_DIR / "validation_summary.json"

    with consolidated_path.open("w", encoding="utf-8") as file:
        json.dump(
            validation_reports,
            file,
            indent=2,
            ensure_ascii=False
        )

    logger.info("Structure validation completed.")


if __name__ == "__main__":
    main()