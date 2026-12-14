
# chroma_index.py

import logging
import json
from pathlib import Path
from typing import Optional

import chromadb
import numpy as np

from src.models.chunk import Chunk

logger = logging.getLogger(__name__)


class ChromaIndex:
    """
    Persistent local dense vector index using ChromaDB.

    Stores original chunk text, embeddings and regulatory metadata.
    """

    def __init__(
        self,
        persist_directory: Path,
        collection_name: str = "reg_rag_chunks"
    ):
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        # PersistentClient saves the database locally.
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory)
        )

        # Cosine distance is appropriate for normalised embeddings.
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

        logger.info(
            "ChromaDB initialised. Collection: %s | Existing records: %s",
            collection_name,
            self.collection.count()
        )

    @staticmethod
    def _metadata_from_chunk(chunk: Chunk) -> dict:
        """
        Converts Pydantic chunk metadata into ChromaDB-compatible values.

        ChromaDB metadata supports primitive values, so lists are
        serialised as JSON strings.
        """

        return {
            "document_id": chunk.document_id,
            "source_filename": chunk.source_filename,
            "source_node_id": chunk.source_node_id or "",
            "article_number": chunk.article_number or "",
            "article_title": chunk.article_title or "",
            "clause_number": chunk.clause_number or "",
            "chunk_type": chunk.chunk_type,
            "page_start": chunk.page_start if chunk.page_start is not None else -1,
            "page_end": chunk.page_end if chunk.page_end is not None else -1,
            "chunk_index": chunk.chunk_index,
            "token_count": chunk.token_count,
            "source_pages": json.dumps(chunk.source_pages),
            "source_node_ids": json.dumps(chunk.source_node_ids),
            "clause_numbers": json.dumps(chunk.clause_numbers),
            "parent_path": json.dumps(chunk.parent_path),
            "chunking_version": chunk.chunking_version
        }

    def upsert(
        self,
        chunks: list[Chunk],
        embeddings: np.ndarray,
        batch_size: int = 100
    ) -> None:
        """
        Inserts or updates chunks and their corresponding embeddings.

        The order of chunks and embeddings must match exactly.
        """

        if not chunks:
            raise ValueError("No chunks supplied for indexing.")

        embeddings = np.asarray(embeddings, dtype=np.float32)

        if embeddings.ndim != 2:
            raise ValueError("Embeddings must be a two-dimensional array.")

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Number of chunks does not match number of embeddings."
            )

        if embeddings.shape[1] != 384:
            raise ValueError(
                f"Expected 384 dimensions, received {embeddings.shape[1]}."
            )

        if not np.isfinite(embeddings).all():
            raise ValueError("Embeddings contain invalid numerical values.")

        chunk_ids = [chunk.chunk_id for chunk in chunks]

        if len(chunk_ids) != len(set(chunk_ids)):
            raise ValueError("Duplicate chunk IDs detected.")

        # ChromaDB upsert processes records in manageable batches.
        for start in range(0, len(chunks), batch_size):
            batch_chunks = chunks[start:start + batch_size]
            batch_embeddings = embeddings[start:start + batch_size]

            self.collection.upsert(
                ids=[chunk.chunk_id for chunk in batch_chunks],
                embeddings=batch_embeddings.tolist(),
                documents=[chunk.content for chunk in batch_chunks],
                metadatas=[
                    self._metadata_from_chunk(chunk)
                    for chunk in batch_chunks
                ]
            )

        logger.info(
            "Indexed %s chunks. Collection count: %s",
            len(chunks),
            self.collection.count()
        )

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 10,
        document_id: Optional[str] = None
    ) -> dict:
        """
        Searches the dense index using a query embedding.

        Returns original text, metadata and cosine distance.
        """

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32
        ).reshape(-1)

        if query_embedding.shape[0] != 384:
            raise ValueError("Query embedding must have 384 dimensions.")

        if not np.isfinite(query_embedding).all():
            raise ValueError("Query embedding contains invalid values.")

        if not np.isclose(np.linalg.norm(query_embedding), 1.0, atol=1e-3):
            raise ValueError("Query embedding must be normalised.")

        if self.collection.count() == 0:
            raise RuntimeError("The ChromaDB collection is empty.")

        filters = (
            {"document_id": document_id}
            if document_id else None
        )

        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=min(top_k, self.collection.count()),
            where=filters,
            include=["documents", "metadatas", "distances"]
        )

        return results

    def delete_by_document(self, document_id: str) -> None:
        """Deletes all indexed chunks belonging to a document."""

        self.collection.delete(
            where={"document_id": document_id}
        )

        logger.info("Deleted indexed document: %s", document_id)

    def get_stats(self) -> dict:
        """Returns basic collection statistics."""

        return {
            "collection_name": self.collection.name,
            "record_count": self.collection.count(),
            "persist_directory": str(self.persist_directory)
        }