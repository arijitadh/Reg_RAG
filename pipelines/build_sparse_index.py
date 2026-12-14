
# build_sparse_index.py

import json
import logging

from config.paths import CHUNK_DIR, SPARSE_DIR
from config.logging import setup_logging

from src.models.chunk import Chunk
from src.indexing.bm25_index import BM25Index

logger = logging.getLogger(__name__)

DOCUMENT_IDS = ["CBUAE_EN_5974_VER1", "CBUAE_EN_5996_VER1"]


def load_chunks():
    """Load all persisted regulatory chunks."""

    chunks = []

    for document_id in DOCUMENT_IDS:

        path = CHUNK_DIR / f"{document_id}_chunks.jsonl"

        if not path.exists():
            raise FileNotFoundError(f"Chunk file not found: {path}")

        with path.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):

                if not line.strip():
                    continue

                try:
                    chunks.append(Chunk.model_validate(json.loads(line)))
                except Exception as exc:
                    raise ValueError(
                        f"Invalid chunk in {path.name}, line {line_number}: {exc}"
                    ) from exc

        logger.info("Loaded chunks: %s | %s", document_id, path.name)

    return chunks


def main():

    setup_logging()

    logger.info("Starting Reg_RAG BM25 indexing.")

    # Step 1: Load the existing chunks.
    chunks = load_chunks()

    logger.info("Total chunks loaded: %s", len(chunks))

    # Step 2: Initialise BM25.
    index = BM25Index(persist_directory=SPARSE_DIR)

    # Step 3: Build the sparse index.
    index.build(chunks)

    # Step 4: Persist the index.
    index.save()

    # Step 5: Display statistics.
    logger.info("BM25 indexing completed.")
    logger.info("Index statistics: %s", index.get_stats())


if __name__ == "__main__":
    main()