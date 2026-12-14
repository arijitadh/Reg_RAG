
# diagnose_structure_gaps.py

import json
import logging
import re
from collections import defaultdict
from pathlib import Path

from config.paths import EXTRACTED_DIR, STRUCTURED_DIR
from src.models.document import PageRecord
from src.models.section import StructuralMarker, SectionNode
from src.structure.content_assembler import SectionContentAssembler


# Configure basic console logging for this standalone diagnostic.
logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

DOCUMENTS = {
    "CBUAE_EN_5974_VER1": list(range(1, 19)),
    "CBUAE_EN_5996_VER1": list(range(1, 14)),
}

CONTEXT_LINES = 5

# Broad candidate pattern for locating possible Article headings.
# This is intentionally more permissive than the production detector.
ARTICLE_CANDIDATE_PATTERN = re.compile(
    r"^\s*(?:Article|ARTICLE)\s*\(?\s*(\d+[A-Za-z]?)\s*\)?\s*[:.\-]?\s*(.*)$",
    re.IGNORECASE,
)


def load_jsonl(path: Path, model_class):
    """Load JSONL records and validate each record using its Pydantic model."""
    records = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                records.append(model_class.model_validate(json.loads(line)))
            except Exception as exc:
                logger.warning(
                    "Invalid record in %s at line %s: %s",
                    path.name, line_number, exc
                )

    return records


def load_hierarchy(path: Path) -> list[SectionNode]:
    """Load hierarchy JSON while supporting common root/list wrapper formats."""
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict) and "node_id" in data:
        root_data = [data]
    elif isinstance(data, list):
        root_data = data
    elif isinstance(data, dict):
        root_data = next(
            (
                value for value in data.values()
                if isinstance(value, list)
                and value
                and isinstance(value[0], dict)
                and "node_id" in value[0]
            ),
            None,
        )

        if root_data is None:
            raise ValueError(f"Could not identify hierarchy roots in {path}")

    else:
        raise ValueError(f"Unsupported hierarchy format: {path}")

    return [SectionNode.model_validate(item) for item in root_data]


def flatten_nodes(nodes: list[SectionNode]) -> list[SectionNode]:
    """Return every hierarchy node, including nested children."""
    result = []

    def visit(node):
        result.append(node)

        for child in node.children:
            visit(child)

    for root in nodes:
        visit(root)

    return result


def get_document_files(document_id: str):
    """Resolve the established extracted and structured file locations."""
    return {
        "pages": EXTRACTED_DIR / f"{document_id}_pdf.jsonl",
        "markers": STRUCTURED_DIR / f"{document_id}_markers.jsonl",
        "hierarchy": STRUCTURED_DIR / f"{document_id}_hierarchy.json",
    }


def print_section(title: str):
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)


def print_page_context(page: PageRecord, line_number: int, radius: int = CONTEXT_LINES):
    """Print original extracted PDF lines around a specified one-based line number."""
    lines = page.raw_text.splitlines()
    start = max(0, line_number - radius - 1)
    end = min(len(lines), line_number + radius)

    print(
        f"\n  PDF page: {page.page_number} | "
        f"Requested line: {line_number} | "
        f"Available lines: {len(lines)}"
    )

    for index in range(start, end):
        marker = ">>" if index + 1 == line_number else "  "
        print(f"  {marker} L{index + 1}: {lines[index]}")


def inspect_missing_articles(document_id: str, pages: list[PageRecord],
                             markers: list[StructuralMarker],
                             expected_articles: list[int]):
    """Compare detected Article numbers and search PDF text for possible missed headings."""
    detected = {
        int(marker.number)
        for marker in markers
        if marker.marker_type == "ARTICLE"
        and marker.number
        and marker.number.isdigit()
    }

    expected = set(expected_articles)
    missing = sorted(expected - detected)

    print_section(f"MISSING ARTICLE INVESTIGATION: {document_id}")

    print(f"Detected Articles: {sorted(detected)}")
    print(f"Expected Articles: {expected_articles}")
    print(f"Missing Articles:  {missing}")

    if not missing:
        print("\nNo missing Article numbers identified.")
        return

    print("\nSearching original extracted PDF text for possible missed headings...")

    candidates_found = 0

    for page in pages:
        for line_number, line in enumerate(page.raw_text.splitlines(), start=1):
            match = ARTICLE_CANDIDATE_PATTERN.match(line)

            if not match:
                continue

            article_number = match.group(1)

            if not article_number.isdigit() or int(article_number) not in missing:
                continue

            candidates_found += 1
            print(
                f"\nPOSSIBLE MISSED ARTICLE {article_number} "
                f"| Page {page.page_number} | Line {line_number}"
            )
            print_page_context(page, line_number)

    if candidates_found == 0:
        print(
            "\nNo explicit Article headings found using the broad candidate pattern. "
            "Inspect the page text manually for unusual formatting or extraction issues."
        )


def inspect_empty_nodes(document_id: str, pages: list[PageRecord],
                        markers: list[StructuralMarker],
                        hierarchy: list[SectionNode]):
    """Investigate empty nodes and their neighbouring structural markers."""
    print_section(f"EMPTY NODE INVESTIGATION: {document_id}")

    assembled_trees = SectionContentAssembler().assemble(
        page_records=pages,
        markers=markers,
        document_trees=hierarchy,
    )

    nodes = flatten_nodes(assembled_trees)

    empty_direct = [
        node for node in nodes
        if node.node_type != "DOCUMENT" and not node.direct_content.strip()
    ]

    empty_total = [
        node for node in nodes
        if node.node_type != "DOCUMENT" and not node.content.strip()
    ]

    print(f"Total hierarchy nodes:       {len(nodes)}")
    print(f"Empty direct-content nodes:  {len(empty_direct)}")
    print(f"Empty aggregated nodes:      {len(empty_total)}")

    pages_by_number = {
        page.page_number: page
        for page in pages
        if page.page_number is not None
    }

    markers_by_document = defaultdict(list)

    for marker in markers:
        markers_by_document[marker.document_id].append(marker)

    document_markers = sorted(
        markers_by_document[document_id],
        key=lambda marker: (marker.page_number or 0, marker.line_number),
    )

    marker_positions = {
        (
            marker.marker_type,
            marker.number,
            marker.page_number,
            marker.line_number,
        ): index
        for index, marker in enumerate(document_markers)
    }

    for node in empty_direct:
        print_section(
            f"EMPTY NODE: {node.node_type} {node.number or ''} "
            f"| Page {node.page_start} | Line {node.line_start}"
        )

        print(f"Node ID: {node.node_id}")
        print(f"Title:   {node.title}")
        print(f"Parent:  {node.parent_id}")
        print(f"Children: {len(node.children)}")

        key = (node.node_type, node.number, node.page_start, node.line_start)
        marker_index = marker_positions.get(key)

        if marker_index is None:
            print("\nWARNING: No exact matching structural marker was found.")
            print("Checking markers on the same page instead.")

            nearby = [
                marker for marker in document_markers
                if marker.page_number == node.page_start
            ]

            for marker in nearby[:10]:
                print(
                    f"  {marker.marker_type} {marker.number} "
                    f"| Line {marker.line_number} | {marker.original_line}"
                )

        else:
            previous_marker = (
                document_markers[marker_index - 1]
                if marker_index > 0 else None
            )
            current_marker = document_markers[marker_index]
            next_marker = (
                document_markers[marker_index + 1]
                if marker_index + 1 < len(document_markers) else None
            )

            print("\nStructural marker sequence:")

            for label, marker in [
                ("PREVIOUS", previous_marker),
                ("CURRENT ", current_marker),
                ("NEXT    ", next_marker),
            ]:
                if marker:
                    print(
                        f"  {label}: {marker.marker_type} {marker.number} "
                        f"| Page {marker.page_number} | Line {marker.line_number} "
                        f"| {marker.original_line}"
                    )

        page = pages_by_number.get(node.page_start)

        if page and node.line_start:
            print("\nOriginal PDF text around the node:")
            print_page_context(page, node.line_start)

        if node.children:
            print("\nChild nodes:")
            for child in node.children:
                print(
                    f"  {child.node_type} {child.number or ''} "
                    f"| Direct chars: {len(child.direct_content)} "
                    f"| Total chars: {len(child.content)}"
                )

    if empty_total:
        print_section("NODES WITH EMPTY AGGREGATED CONTENT")

        for node in empty_total:
            print(
                f"{node.node_type} {node.number or ''} "
                f"| Page {node.page_start} | Line {node.line_start} "
                f"| Node ID: {node.node_id}"
            )


def diagnose_document(document_id: str, expected_articles: list[int]):
    """Run all read-only structural diagnostics for one document."""
    print_section(f"DOCUMENT DIAGNOSTIC: {document_id}")

    paths = get_document_files(document_id)

    for file_type, path in paths.items():
        if not path.exists():
            raise FileNotFoundError(
                f"Missing {file_type} file: {path}"
            )

    pages = load_jsonl(paths["pages"], PageRecord)
    markers = load_jsonl(paths["markers"], StructuralMarker)
    hierarchy = load_hierarchy(paths["hierarchy"])

    print(f"PDF pages loaded:       {len(pages)}")
    print(f"Structural markers:     {len(markers)}")
    print(f"Hierarchy root nodes:   {len(hierarchy)}")
    print(f"Hierarchy total nodes:  {len(flatten_nodes(hierarchy))}")

    inspect_missing_articles(
        document_id=document_id,
        pages=pages,
        markers=markers,
        expected_articles=expected_articles,
    )

    inspect_empty_nodes(
        document_id=document_id,
        pages=pages,
        markers=markers,
        hierarchy=hierarchy,
    )


def main():
    """Run diagnostics for both regulatory documents."""
    print_section("Reg_RAG STRUCTURAL GAP DIAGNOSTICS")
    print("Read-only inspection. No source files will be modified.")

    for document_id, expected_articles in DOCUMENTS.items():
        try:
            diagnose_document(document_id, expected_articles)
        except Exception:
            logger.exception("Diagnostic failed for %s", document_id)

    print_section("DIAGNOSTICS COMPLETED")


if __name__ == "__main__":
    main()