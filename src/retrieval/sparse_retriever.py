
# sparse_retriever.py

import logging
import time
from typing import Optional

from src.indexing.bm25_index import BM25Index
from src.models.retrieval_result import SearchHit

logger = logging.getLogger(__name__)


class SparseRetriever:
    """
    Performs keyword-based retrieval using BM25.
    """

    def __init__(self, sparse_index: BM25Index, top_k: int = 15):
        self.sparse_index = sparse_index
        self.top_k = top_k

    def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        document_id: Optional[str] = None,
    ) -> list[SearchHit]:

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        result_limit = self.top_k if top_k is None else top_k

        if result_limit < 1:
            raise ValueError("top_k must be greater than zero.")

        start_time = time.perf_counter()

        raw_results = self.sparse_index.search(
            query=query,
            top_k=result_limit,
            document_id=document_id,
        )

        hits = []

        for rank, result in enumerate(raw_results, start=1):

            hits.append(
                SearchHit(
                    chunk_id=result["chunk_id"],
                    rank=rank,
                    score=result["score"],
                    method="SPARSE",
                    content=result["content"],
                    metadata=result["metadata"],
                )
            )

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        logger.info(
            "Sparse retrieval completed. Results: %s | Duration: %.2f ms",
            len(hits),
            elapsed_ms,
        )

        return hits