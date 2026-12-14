
# bm25_index.py

import json
import logging
import pickle
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

logger = logging.getLogger(__name__)


class BM25Index:
    """
    Builds and manages a persistent BM25 sparse retrieval index.
    """

    def __init__(self, persist_directory: Path, index_name: str = "reg_rag_bm25"):
        self.persist_directory = Path(persist_directory)
        self.index_name = index_name
        self.index_path = self.persist_directory / f"{index_name}.pkl"

        self.bm25 = None
        self.chunk_records = []
        self.tokenized_corpus = []

        self.persist_directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def tokenize(text: str) -> list[str]:
        """
        Tokenise regulatory text while preserving important legal terms,
        negations, clause references and punctuation within numeric references.
        """

        if not text or not text.strip():
            return []

        # Preserve alphanumeric terms, decimals and common regulatory references.
        return re.findall(r"[a-zA-Z0-9]+(?:[.\-][a-zA-Z0-9]+)*", text.lower())

    def build(self, chunks):
        """Build the BM25 index from retrieval-ready chunks."""

        if not chunks:
            raise ValueError("Cannot build BM25 index from empty chunks.")

        records = []
        corpus = []
        chunk_ids = set()

        for chunk in chunks:

            if not chunk.content.strip():
                continue

            if chunk.chunk_id in chunk_ids:
                raise ValueError(f"Duplicate chunk ID: {chunk.chunk_id}")

            chunk_ids.add(chunk.chunk_id)

            tokens = self.tokenize(chunk.content)

            if not tokens:
                continue

            # Preserve the original chunk and its metadata.
            records.append({
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "source_filename": chunk.source_filename,
                "content": chunk.content,
                "metadata": {
                    "document_id": chunk.document_id,
                    "source_filename": chunk.source_filename,
                    "article_number": chunk.article_number,
                    "article_title": chunk.article_title,
                    "clause_number": chunk.clause_number,
                    "clause_numbers": chunk.clause_numbers,
                    "parent_path": chunk.parent_path,
                    "chunk_type": chunk.chunk_type,
                    "page_start": chunk.page_start,
                    "page_end": chunk.page_end,
                    "source_pages": chunk.source_pages,
                    "chunk_index": chunk.chunk_index,
                }
            })

            corpus.append(tokens)

        if not records:
            raise ValueError("No valid chunks available for BM25 indexing.")

        self.bm25 = BM25Okapi(corpus)
        self.chunk_records = records
        self.tokenized_corpus = corpus

        logger.info("BM25 index built. Records: %s", len(records))

    def save(self):
        """Persist the BM25 index and associated chunk records."""

        if self.bm25 is None:
            raise RuntimeError("BM25 index has not been built.")

        payload = {
            "bm25": self.bm25,
            "chunk_records": self.chunk_records,
            "tokenized_corpus": self.tokenized_corpus,
        }

        with self.index_path.open("wb") as file:
            pickle.dump(payload, file, protocol=pickle.HIGHEST_PROTOCOL)

        logger.info("BM25 index saved: %s", self.index_path)

    def load(self):
        """Load an existing persistent BM25 index."""

        if not self.index_path.exists():
            raise FileNotFoundError(f"BM25 index not found: {self.index_path}")

        with self.index_path.open("rb") as file:
            payload = pickle.load(file)

        self.bm25 = payload["bm25"]
        self.chunk_records = payload["chunk_records"]
        self.tokenized_corpus = payload["tokenized_corpus"]

        logger.info(
            "BM25 index loaded. Records: %s",
            len(self.chunk_records)
        )

    def search(self, query: str, top_k: int = 10, document_id: str | None = None):
        """Return the highest-scoring BM25 documents."""

        if self.bm25 is None:
            raise RuntimeError("BM25 index is not loaded or built.")

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be greater than zero.")

        query_tokens = self.tokenize(query)

        if not query_tokens:
            return []

        scores = self.bm25.get_scores(query_tokens)

        # Apply the optional document filter.
        candidates = [
            (index, float(score))
            for index, score in enumerate(scores)
            if document_id is None
            or self.chunk_records[index]["document_id"] == document_id
        ]

        candidates.sort(key=lambda item: item[1], reverse=True)

        results = []

        for index, score in candidates[:top_k]:

            if score <= 0:
                continue

            results.append({
                **self.chunk_records[index],
                "score": score,
            })

        return results

    def get_stats(self):
        """Return basic index statistics."""

        return {
            "index_name": self.index_name,
            "record_count": len(self.chunk_records),
            "persist_directory": str(self.persist_directory),
            "index_path": str(self.index_path),
        }