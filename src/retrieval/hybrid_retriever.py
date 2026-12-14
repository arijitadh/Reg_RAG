
# hybrid_retriever.py

import logging
import time
from typing import Optional

from src.retrieval.dense_retriever import DenseRetriever
from src.retrieval.sparse_retriever import SparseRetriever
from src.retrieval.rrf import reciprocal_rank_fusion
from src.models.retrieval_result import RankedHit

logger = logging.getLogger(__name__)


class HybridRetriever:
    """
    Combines Dense and Sparse retrieval using Reciprocal Rank Fusion.
    """

    def __init__(
        self,
        dense_retriever: DenseRetriever,
        sparse_retriever: SparseRetriever,
        dense_top_k: int = 15,
        sparse_top_k: int = 15,
        rrf_k: int = 60,
        final_top_k: int = 20,
    ):

        self.dense_retriever = dense_retriever
        self.sparse_retriever = sparse_retriever

        self.dense_top_k = dense_top_k
        self.sparse_top_k = sparse_top_k
        self.rrf_k = rrf_k
        self.final_top_k = final_top_k

    def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        document_id: Optional[str] = None,
    ) -> list[RankedHit]:

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        result_limit = self.final_top_k if top_k is None else top_k

        if result_limit < 1:
            raise ValueError("top_k must be greater than zero.")

        start_time = time.perf_counter()

        # Step 1: Perform Dense retrieval.
        dense_results = self.dense_retriever.search(
            query=query,
            top_k=self.dense_top_k,
            document_id=document_id,
        )

        # Step 2: Perform Sparse retrieval.
        sparse_results = self.sparse_retriever.search(
            query=query,
            top_k=self.sparse_top_k,
            document_id=document_id,
        )

        # Step 3: Combine both rankings using RRF.
        hybrid_results = reciprocal_rank_fusion(
            dense_results=dense_results,
            sparse_results=sparse_results,
            k=self.rrf_k,
            top_k=result_limit,
        )

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        logger.info(
            "Hybrid retrieval completed. Dense: %s | Sparse: %s | "
            "Hybrid: %s | Duration: %.2f ms",
            len(dense_results),
            len(sparse_results),
            len(hybrid_results),
            elapsed_ms,
        )

        return hybrid_results