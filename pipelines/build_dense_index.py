
# build_dense_index.py

import json
import logging

import numpy as np

from config.paths import CHUNK_DIR, DENSE_DIR
from src.models.chunk import Chunk
from src.embeddings.embedding_generator import EmbeddingGenerator
from src.indexing.chroma_index import ChromaIndex

from config.logging import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


def load_chunks(file_path):
    """Loads validated chunks from a JSONL file."""

    chunks = []

    with open(file_path, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(Chunk.model_validate_json(line))

    return chunks


def main():

    logger.info("Starting dense indexing pipeline.")

    chunk_files = sorted(CHUNK_DIR.glob("*_chunks.jsonl"))

    if not chunk_files:
        raise FileNotFoundError(
            f"No chunk files found in {CHUNK_DIR}"
        )

    # Load all regulatory chunks.
    chunks = []

    for file_path in chunk_files:
        document_chunks = load_chunks(file_path)
        chunks.extend(document_chunks)

        logger.info(
            "Loaded %s chunks from %s",
            len(document_chunks),
            file_path.name
        )

    # Validate chunk IDs before embedding.
    chunk_ids = [chunk.chunk_id for chunk in chunks]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Duplicate chunk IDs across source files.")

    logger.info("Total chunks loaded: %s", len(chunks))

    # Generate embeddings using the configured local model.
    embedder = EmbeddingGenerator(
        model_name="BAAI/bge-small-en-v1.5",
        device="cpu",
        batch_size=8
    )

    embeddings = embedder.embed_chunks(chunks)

    logger.info(
        "Generated embedding matrix: %s",
        embeddings.shape
    )

    # Create the persistent ChromaDB index.
    index = ChromaIndex(
        persist_directory=DENSE_DIR,
        collection_name="reg_rag_chunks"
    )

    # Insert or update chunks and vectors.
    index.upsert(
        chunks=chunks,
        embeddings=embeddings
    )

    # Verify indexing.
    stats = index.get_stats()

    logger.info("Dense indexing completed.")
    logger.info("Index statistics: %s", stats)

    if stats["record_count"] != len(chunks):
        raise RuntimeError(
            f"Index count mismatch. Expected {len(chunks)}, "
            f"found {stats['record_count']}."
        )

    print("\nDENSE INDEXING COMPLETED")
    print("------------------------")
    print(f"Chunks loaded:       {len(chunks)}")
    print(f"Embedding dimensions: {embeddings.shape[1]}")
    print(f"Indexed records:     {stats['record_count']}")
    print(f"Storage location:    {stats['persist_directory']}")


if __name__ == "__main__":
    main()