
# inspect_chunks.py

import json
import logging
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from config.paths import CHUNK_DIR


# Configure logging.
logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


# Regulatory documents to inspect.
DOCUMENT_IDS = ["CBUAE_EN_5974_VER1", "CBUAE_EN_5996_VER1"]

# Number of characters to display for each sample chunk.
PREVIEW_LENGTH = 1500

# Number of chunks to display for each chunk type.
SAMPLES_PER_TYPE = 2


def load_chunks(path: Path) -> list[dict]:
    """Load generated chunks from a JSONL file."""
    chunks = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                chunk = json.loads(line)
                chunks.append(chunk)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON in {path.name}, line {line_number}: {exc}"
                ) from exc

    return chunks


def percentile(values: list[int], percentage: int):
    """Calculate a simple percentile without external dependencies."""
    if not values:
        return 0

    ordered = sorted(values)
    index = round((percentage / 100) * (len(ordered) - 1))
    return ordered[index]


def print_header(title: str):
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)


def inspect_token_distribution(chunks: list[dict]):
    """Display token-count statistics and distribution."""
    token_counts = [
        chunk.get("token_count", 0)
        for chunk in chunks
    ]

    if not token_counts:
        print("No token counts available.")
        return

    print_header("TOKEN COUNT DISTRIBUTION")

    print(f"Minimum:          {min(token_counts)}")
    print(f"Maximum:          {max(token_counts)}")
    print(f"Mean:             {statistics.mean(token_counts):.1f}")
    print(f"Median:           {statistics.median(token_counts):.1f}")
    print(f"90th percentile:  {percentile(token_counts, 90)}")
    print(f"Chunks > 450:     {sum(count > 450 for count in token_counts)}")

    buckets = {
        "0-100": 0,
        "101-250": 0,
        "251-450": 0,
        "Above 450": 0,
    }

    for count in token_counts:
        if count <= 100:
            buckets["0-100"] += 1
        elif count <= 250:
            buckets["101-250"] += 1
        elif count <= 450:
            buckets["251-450"] += 1
        else:
            buckets["Above 450"] += 1

    print("\nToken count buckets:")

    for label, count in buckets.items():
        percentage = count / len(chunks) * 100
        print(f"  {label:12} {count:4} chunks ({percentage:5.1f}%)")


def inspect_chunk_types(chunks: list[dict]):
    """Display the number and average size of each chunk type."""
    print_header("CHUNK TYPE DISTRIBUTION")

    type_groups = defaultdict(list)

    for chunk in chunks:
        chunk_type = chunk.get("chunk_type", "UNKNOWN")
        type_groups[chunk_type].append(chunk)

    for chunk_type, group in sorted(type_groups.items()):
        average = statistics.mean(
            chunk.get("token_count", 0) for chunk in group
        )

        print(
            f"{chunk_type:12} | "
            f"Count: {len(group):4} | "
            f"Average tokens: {average:.1f}"
        )


def inspect_articles(chunks: list[dict]):
    """Display chunk distribution by Article."""
    print_header("ARTICLE DISTRIBUTION")

    article_groups = defaultdict(list)

    for chunk in chunks:
        article = chunk.get("article_number") or "UNASSIGNED"
        article_groups[article].append(chunk)

    for article, group in sorted(
        article_groups.items(),
        key=lambda item: (
            0, float(item[0])
        ) if item[0].replace(".", "", 1).isdigit()
        else (1, item[0])
    ):
        average = statistics.mean(
            chunk.get("token_count", 0) for chunk in group
        )

        print(
            f"Article {article:12} | "
            f"Chunks: {len(group):3} | "
            f"Average tokens: {average:.1f}"
        )


def inspect_metadata(chunks: list[dict]):
    """Identify missing metadata and page provenance."""
    print_header("METADATA QUALITY CHECK")

    checks = {
        "Missing chunk_id": lambda c: not c.get("chunk_id"),
        "Missing document_id": lambda c: not c.get("document_id"),
        "Missing source_filename": lambda c: not c.get("source_filename"),
        "Missing article_number": lambda c: not c.get("article_number"),
        "Missing source_node_ids": lambda c: not c.get("source_node_ids"),
        "Missing source_pages": lambda c: not c.get("source_pages"),
        "Missing page_start": lambda c: c.get("page_start") is None,
        "Missing page_end": lambda c: c.get("page_end") is None,
        "Empty content": lambda c: not str(c.get("content", "")).strip(),
        "Invalid token count": lambda c: c.get("token_count", 0) <= 0,
    }

    for label, condition in checks.items():
        affected = sum(condition(chunk) for chunk in chunks)
        print(f"{label:28} : {affected:4} / {len(chunks)}")

    # Check duplicate chunk IDs.
    chunk_ids = [
        chunk.get("chunk_id")
        for chunk in chunks
        if chunk.get("chunk_id")
    ]

    duplicates = [
        chunk_id
        for chunk_id, count in Counter(chunk_ids).items()
        if count > 1
    ]

    print(f"\nDuplicate chunk IDs: {len(duplicates)}")

    for chunk_id in duplicates[:10]:
        print(f"  {chunk_id}")


def inspect_page_provenance(chunks: list[dict]):
    """Check whether chunk page references are logically consistent."""
    print_header("PAGE PROVENANCE CHECK")

    invalid_ranges = []
    inconsistent_pages = []

    for chunk in chunks:
        start = chunk.get("page_start")
        end = chunk.get("page_end")
        pages = chunk.get("source_pages") or []

        if start is not None and end is not None and start > end:
            invalid_ranges.append(chunk.get("chunk_id"))

        if pages and start is not None and end is not None:
            if min(pages) < start or max(pages) > end:
                inconsistent_pages.append(chunk.get("chunk_id"))

    print(f"Invalid page ranges:              {len(invalid_ranges)}")
    print(f"Inconsistent source page ranges:  {len(inconsistent_pages)}")

    for chunk_id in (invalid_ranges + inconsistent_pages)[:10]:
        print(f"  {chunk_id}")


def inspect_samples(chunks: list[dict]):
    """Display representative complete chunk previews by chunk type."""
    print_header("REPRESENTATIVE CHUNK CONTENT")

    type_groups = defaultdict(list)

    for chunk in chunks:
        type_groups[chunk.get("chunk_type", "UNKNOWN")].append(chunk)

    for chunk_type, group in sorted(type_groups.items()):
        print_header(f"SAMPLES: {chunk_type}")

        # Display the largest chunks first to inspect content-rich examples.
        group = sorted(
            group,
            key=lambda c: c.get("token_count", 0),
            reverse=True,
        )

        for index, chunk in enumerate(group[:SAMPLES_PER_TYPE], start=1):
            print(f"\nSample {index}")
            print("-" * 80)

            print(f"Chunk ID:       {chunk.get('chunk_id')}")
            print(f"Article:        {chunk.get('article_number')}")
            print(f"Clause:         {chunk.get('clause_number')}")
            print(f"Chunk type:     {chunk.get('chunk_type')}")
            print(f"Token count:    {chunk.get('token_count')}")
            print(f"Pages:          {chunk.get('source_pages')}")
            print(f"Source nodes:   {chunk.get('source_node_ids')}")

            content = chunk.get("content", "")
            print("\nContent:")
            print(content[:PREVIEW_LENGTH])

            if len(content) > PREVIEW_LENGTH:
                print(
                    f"\n[Preview truncated. Total characters: {len(content)}]"
                )


def inspect_document(document_id: str):
    """Run all inspection checks for one regulatory document."""
    path = CHUNK_DIR / f"{document_id}_chunks.jsonl"

    if not path.exists():
        logger.error("Chunk file not found: %s", path)
        return

    chunks = load_chunks(path)

    print_header(f"DOCUMENT: {document_id}")

    print(f"File:          {path}")
    print(f"Total chunks:  {len(chunks)}")

    if not chunks:
        print("No chunks available.")
        return

    inspect_token_distribution(chunks)
    inspect_chunk_types(chunks)
    inspect_articles(chunks)
    inspect_metadata(chunks)
    inspect_page_provenance(chunks)
    inspect_samples(chunks)


def main():
    """Inspect all configured regulatory documents."""
    print_header("Reg_RAG CHUNK QUALITY INSPECTION")

    for document_id in DOCUMENT_IDS:
        inspect_document(document_id)

    print_header("INSPECTION COMPLETED")


if __name__ == "__main__":
    main()
