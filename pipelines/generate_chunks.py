
# generate_chunks.py

import json
import logging
from collections import Counter
from pathlib import Path

from config.paths import EXTRACTED_DIR, STRUCTURED_DIR, CHUNK_DIR
from config.logging import setup_logging

from src.models.document import PageRecord
from src.models.section import StructuralMarker, SectionNode

from src.structure.content_assembler import SectionContentAssembler

from src.chunking.structural_chunker import StructuralChunker
from src.chunking.semantic_chunker import SemanticChunker
from src.chunking.chunk_merger import ChunkMerger
from src.chunking.overlap_manager import OverlapManager
from src.chunking.metadata_enricher import MetadataEnricher


logger = logging.getLogger(__name__)

# Initial regulatory document inventory.
DOCUMENT_IDS = [
    "CBUAE_EN_5974_VER1",
    "CBUAE_EN_5996_VER1",
]

# Initial chunking configuration.
TARGET_TOKENS = 350
MAX_TOKENS = 450
OVERLAP_TOKENS = 40

MERGE_MIN_TOKENS = 100
MERGE_MAX_TOKENS = 450

ENABLE_OVERLAP = False


def load_jsonl(path: Path, model_class):
    """Load JSONL records and validate them using their Pydantic model."""
    records = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                records.append(model_class.model_validate(json.loads(line)))
            except Exception as exc:
                raise ValueError(
                    f"Invalid record in {path.name}, line {line_number}: {exc}"
                ) from exc

    return records


def load_hierarchy(path: Path) -> list[SectionNode]:
    """Load the persisted regulatory hierarchy."""
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict) and "node_id" in data:
        data = [data]

    if not isinstance(data, list):
        raise ValueError(f"Unexpected hierarchy format: {path}")

    return [SectionNode.model_validate(item) for item in data]


def save_chunks(chunks, document_id: str) -> Path:
    """Persist generated chunks as UTF-8 JSONL."""
    CHUNK_DIR.mkdir(parents=True, exist_ok=True)

    output_path = CHUNK_DIR / f"{document_id}_chunks.jsonl"

    with output_path.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(
                json.dumps(
                    chunk.model_dump(),
                    ensure_ascii=False
                ) + "\n"
            )

    return output_path


def validate_chunks(chunks, document_id: str):
    """Run basic integrity checks before saving chunks."""
    errors = []
    chunk_ids = [chunk.chunk_id for chunk in chunks]

    if len(chunk_ids) != len(set(chunk_ids)):
        errors.append("Duplicate chunk IDs detected.")

    for chunk in chunks:
        if not chunk.content.strip():
            errors.append(f"Empty chunk: {chunk.chunk_id}")

        if chunk.token_count <= 0:
            errors.append(f"Invalid token count: {chunk.chunk_id}")

        if chunk.page_start and chunk.page_end:
            if chunk.page_start > chunk.page_end:
                errors.append(f"Invalid page range: {chunk.chunk_id}")

    if errors:
        for error in errors:
            logger.error("%s | %s", document_id, error)

        raise ValueError(
            f"Chunk validation failed for {document_id}: {len(errors)} errors."
        )

    logger.info(
        "%s | Chunk validation passed. Total chunks: %s",
        document_id,
        len(chunks),
    )


def generate_document_chunks(document_id: str):
    """Execute the complete chunk-generation pipeline for one document."""

    logger.info("=" * 70)
    logger.info("Starting chunk generation: %s", document_id)

    # Step 1: Resolve input files.
    pages_path = EXTRACTED_DIR / f"{document_id}_pdf.jsonl"
    markers_path = STRUCTURED_DIR / f"{document_id}_markers.jsonl"
    hierarchy_path = STRUCTURED_DIR / f"{document_id}_hierarchy.json"

    for path in [pages_path, markers_path, hierarchy_path]:
        if not path.exists():
            raise FileNotFoundError(f"Required input file not found: {path}")

    # Step 2: Load extracted pages, structural markers and hierarchy.
    pages = load_jsonl(pages_path, PageRecord)
    markers = load_jsonl(markers_path, StructuralMarker)
    hierarchy = load_hierarchy(hierarchy_path)

    logger.info(
        "Loaded pages=%s | markers=%s | hierarchy roots=%s",
        len(pages), len(markers), len(hierarchy)
    )

    # Step 3: Assemble content within the regulatory hierarchy.
    assembler = SectionContentAssembler()
    assembled_trees = assembler.assemble(
        page_records=pages,
        markers=markers,
        document_trees=hierarchy,
    )

    # Step 4: Generate structurally aligned chunks.
    structural_chunker = StructuralChunker()
    chunks = structural_chunker.create_chunks(assembled_trees)

    structural_count = len(chunks)

    logger.info("Structural chunks generated: %s", structural_count)

    # Step 5: Split oversized chunks while preserving semantic boundaries.
    semantic_chunker = SemanticChunker(
        target_tokens=TARGET_TOKENS,
        max_tokens=MAX_TOKENS,
        overlap_tokens=OVERLAP_TOKENS,
    )

    chunks = semantic_chunker.create_chunks(chunks)

    semantic_count = len(chunks)

    logger.info(
        "Chunks after semantic processing: %s",
        semantic_count
    )

    # Step 6: Merge small related chunks where permitted.
    merger = ChunkMerger(
        min_tokens=MERGE_MIN_TOKENS,
        max_tokens=MERGE_MAX_TOKENS,
    )

    chunks = merger.merge_chunks(chunks)

    merged_count = len(chunks)

    logger.info("Chunks after merging: %s", merged_count)

    # Step 7: Apply optional overlap management.
    overlap_manager = OverlapManager(
        overlap_tokens=OVERLAP_TOKENS,
        enabled=ENABLE_OVERLAP,
    )

    chunks = overlap_manager.apply_overlap(chunks)

    # Step 8: Enrich chunks with regulatory metadata.
    metadata_enricher = MetadataEnricher()
    chunks = metadata_enricher.enrich(chunks, markers)

    # Step 9: Validate the final chunks.
    validate_chunks(chunks, document_id)

    # Step 10: Persist the final chunks.
    output_path = save_chunks(chunks, document_id)

    # Step 11: Produce a summary.
    type_counts = Counter(chunk.chunk_type for chunk in chunks)

    logger.info("-" * 70)
    logger.info("CHUNK GENERATION SUMMARY: %s", document_id)
    logger.info("Initial structural chunks: %s", structural_count)
    logger.info("After semantic processing: %s", semantic_count)
    logger.info("After merging: %s", merged_count)
    logger.info("Final chunks: %s", len(chunks))
    logger.info("Chunk types: %s", dict(type_counts))
    logger.info(
        "Average token count: %.1f",
        sum(chunk.token_count for chunk in chunks) / max(len(chunks), 1),
    )
    logger.info("Output: %s", output_path)
    logger.info("Completed: %s", document_id)
    logger.info("=" * 70)

    return chunks


def main():
    """Generate chunks for all configured regulatory documents."""
    setup_logging()

    logger.info("Starting Reg_RAG chunk generation.")

    total_chunks = 0

    for document_id in DOCUMENT_IDS:
        chunks = generate_document_chunks(document_id)
        total_chunks += len(chunks)

    logger.info(
        "Chunk generation completed successfully. Total chunks: %s",
        total_chunks,
    )


if __name__ == "__main__":
    main()