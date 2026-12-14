
# reranker.py

import logging
import time
from typing import Optional

from sentence_transformers import CrossEncoder

from src.models.retrieval_result import RankedHit

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """
    Reranks hybrid retrieval candidates using a cross-encoder model.
    """

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L6-v2",
        device: str = "cpu",
        batch_size: int = 8,
    ):

        if batch_size < 1:
            raise ValueError("batch_size must be greater than zero.")

        self.model_name = model_name
        self.device = device
        self.batch_size = batch_size

        logger.info("Loading reranker model: %s", model_name)

        self.model = CrossEncoder(
            model_name,
            device=device,
        )

        logger.info(
            "Reranker loaded successfully. Device: %s",
            device,
        )

    def rerank(
        self,
        query: str,
        candidates: list[RankedHit],
        top_k: Optional[int] = 5,
    ) -> list[RankedHit]:
        """
        Score hybrid candidates and return the highest-ranked results.
        """

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if top_k is not None and top_k < 1:
            raise ValueError("top_k must be greater than zero.")

        if not candidates:
            return []

        start_time = time.perf_counter()

        # Step 1: Create query-document pairs.
        pairs = [
            [query, candidate.content]
            for candidate in candidates
        ]

        # Step 2: Calculate cross-encoder relevance scores.
        scores = self.model.predict(
            pairs,
            batch_size=self.batch_size,
            show_progress_bar=False,
        )

        if len(scores) != len(candidates):
            raise ValueError("Reranker returned an unexpected number of scores.")

        # Step 3: Attach scores to the original candidate objects.
        reranked = []

        for candidate, score in zip(candidates, scores):

            candidate.rerank_score = float(score)
            reranked.append(candidate)

        # Step 4: Sort by descending cross-encoder score.
        reranked.sort(
            key=lambda hit: hit.rerank_score,
            reverse=True,
        )

        # Step 5: Assign the new ranking.
        for rank, candidate in enumerate(reranked, start=1):
            candidate.rerank_rank = rank

        # Step 6: Return the requested number of results.
        if top_k is not None:
            reranked = reranked[:top_k]

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        logger.info(
            "Reranking completed. Candidates: %s | Returned: %s | Duration: %.2f ms",
            len(candidates),
            len(reranked),
            elapsed_ms,
        )

        return reranked