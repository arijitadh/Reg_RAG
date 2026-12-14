
# inspect_assembled_content.py

import json
import logging

from pathlib import Path

from pydantic import ValidationError

from config.paths import EXTRACTED_DIR, STRUCTURED_DIR
from config.logging import setup_logging

from src.models.document import PageRecord
from src.models.section import StructuralMarker, SectionNode
from src.structure.content_assembler import SectionContentAssembler


DOCUMENTS = [
    "CBUAE_EN_5974_VER1",
    "CBUAE_EN_5996_VER1"
]

PREVIEW_LENGTH = 500


def load_jsonl(path: Path, model_class) -> list:
    """Load JSONL records and validate them using the supplied model."""

    records = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                records.append(model_class.model_validate_json(line))
            except ValidationError as exc:
                raise ValueError(
                    f"Invalid record in {path.name}, line {line_number}: {exc}"
                ) from exc

    return records


def load_hierarchy(path: Path) -> list[SectionNode]:
    """Load hierarchy JSON, supporting a root object or a list of roots."""

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    # Support common wrapper formats.
    if isinstance(data, dict):
        for key in ("document_trees", "hierarchy", "roots"):
            if key in data:
                data = data[key]
                break

    if isinstance(data, dict):
        data = [data]

    if not isinstance(data, list):
        raise ValueError(f"Unexpected hierarchy format: {path.name}")

    return [SectionNode.model_validate(item) for item in data]


def walk_nodes(node: SectionNode):
    """Yield every hierarchy node recursively."""

    yield node

    for child in node.children:
        yield from walk_nodes(child)


def inspect_document(document_id: str) -> None:

    print("\n" + "=" * 90)
    print(f"DOCUMENT: {document_id}")
    print("=" * 90)

    page_path = EXTRACTED_DIR / f"{document_id}_pdf.jsonl"
    marker_path = STRUCTURED_DIR / f"{document_id}_markers.jsonl"
    hierarchy_path = STRUCTURED_DIR / f"{document_id}_hierarchy.json"

    required_files = [page_path, marker_path, hierarchy_path]

    for path in required_files:
        if not path.exists():
            raise FileNotFoundError(f"Required file not found: {path}")

    # Load PDF-derived page records, markers and hierarchy.
    pages = load_jsonl(page_path, PageRecord)
    markers = load_jsonl(marker_path, StructuralMarker)
    document_trees = load_hierarchy(hierarchy_path)

    print(f"\nPDF pages loaded:       {len(pages)}")
    print(f"Structural markers:     {len(markers)}")

    # Count hierarchy nodes before assembly.
    all_nodes = [
        node
        for root in document_trees
        for node in walk_nodes(root)
    ]

    article_nodes = [
        node for node in all_nodes
        if node.node_type == "ARTICLE"
    ]

    print(f"Hierarchy nodes:        {len(all_nodes)}")
    print(f"Article nodes:          {len(article_nodes)}")

    # Run the content assembler.
    assembler = SectionContentAssembler()

    assembled_trees = assembler.assemble(
        page_records=pages,
        markers=markers,
        document_trees=document_trees
    )

    all_nodes = [
        node
        for root in assembled_trees
        for node in walk_nodes(root)
    ]

    article_nodes = [
        node for node in all_nodes
        if node.node_type == "ARTICLE"
    ]

    empty_direct = [
        node for node in all_nodes
        if node.node_type != "DOCUMENT" and not node.direct_content.strip()
    ]

    empty_aggregated = [
        node for node in all_nodes
        if node.node_type != "DOCUMENT" and not node.content.strip()
    ]

    print("\nCONTENT ASSEMBLY SUMMARY")
    print("-" * 90)
    print(f"Total hierarchy nodes:          {len(all_nodes)}")
    print(f"Articles:                       {len(article_nodes)}")
    print(f"Nodes with empty direct text:   {len(empty_direct)}")
    print(f"Nodes with empty total text:    {len(empty_aggregated)}")

    print("\nARTICLE CONTENT")
    print("-" * 90)

    for article in article_nodes:

        print(
            f"\nArticle {article.number}: {article.title or 'Untitled'}"
        )
        print(f"  Direct content characters:    {len(article.direct_content)}")
        print(f"  Aggregated content characters:{len(article.content)}")
        print(f"  Source pages:                 {article.source_pages}")
        print(f"  Child nodes:                  {len(article.children)}")

        if article.direct_content:
            preview = article.direct_content[:PREVIEW_LENGTH]
            print(f"\n  Direct content preview:\n  {preview}")

        # Display child clause information.
        for child in article.children[:5]:
            print(
                f"\n  Child: {child.node_type} {child.number}"
                f" | Direct chars: {len(child.direct_content)}"
                f" | Total chars: {len(child.content)}"
                f" | Pages: {child.source_pages}"
            )

            if child.direct_content:
                preview = child.direct_content[:200]
                print(f"    Preview: {preview}")

    print("\nEMPTY DIRECT-CONTENT NODES")
    print("-" * 90)

    for node in empty_direct[:20]:
        print(
            f"{node.node_type} {node.number or ''}"
            f" | Page: {node.page_start}"
            f" | Line: {node.line_start}"
        )

    if len(empty_direct) > 20:
        print(f"... and {len(empty_direct) - 20} more")

    # Report detected Article headings for completeness comparison.
    article_markers = [
        marker for marker in markers
        if marker.marker_type == "ARTICLE"
    ]

    print("\nARTICLE DETECTION CHECK")
    print("-" * 90)
    print(f"Article markers: {len(article_markers)}")
    print(f"Article hierarchy nodes: {len(article_nodes)}")

    if len(article_markers) != len(article_nodes):
        print("WARNING: Article marker and hierarchy counts differ.")

    print("\nInspection completed.")


def main():

    setup_logging()

    for document_id in DOCUMENTS:
        inspect_document(document_id)


if __name__ == "__main__":
    main()