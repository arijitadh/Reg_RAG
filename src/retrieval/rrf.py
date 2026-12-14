
# rrf.py (Reciprocal Rank Fusion)

import logging

from src.models.retrieval_result import SearchHit, RankedHit

logger = logging.getLogger(__name__)


def reciprocal_rank_fusion(
    dense_results: list[SearchHit],
    sparse_results: list[SearchHit],
    k: int = 60,
    top_k: int = 20,
) -> list[RankedHit]:
    """
    Combine Dense and Sparse rankings using Reciprocal Rank Fusion.

    RRF score = sum(1 / (k + rank))
    """

    if k < 1:
        raise ValueError("RRF constant k must be greater than zero.")

    if top_k < 1:
        raise ValueError("top_k must be greater than zero.")

    # Store the combined information for each unique chunk.
    fused = {}

    retrieval_lists = [
        ("DENSE", dense_results),
        ("SPARSE", sparse_results),
    ]

    for method, results in retrieval_lists:

        seen_ids = set()

        for hit in results:

            # Prevent duplicate entries from the same retrieval method.
            if hit.chunk_id in seen_ids:
                continue

            seen_ids.add(hit.chunk_id)

            if hit.chunk_id not in fused:
                fused[hit.chunk_id] = {
                    "score": 0.0,
                    "dense_rank": None,
                    "sparse_rank": None,
                    "content": hit.content,
                    "metadata": hit.metadata,
                    "sources": set(),
                }

            entry = fused[hit.chunk_id]

            # Add the reciprocal rank contribution.
            entry["score"] += 1.0 / (k + hit.rank)
            entry["sources"].add(method)

            # Preserve the original retrieval rank.
            if method == "DENSE":
                entry["dense_rank"] = hit.rank
            else:
                entry["sparse_rank"] = hit.rank

    # Sort by descending RRF score.
    sorted_results = sorted(
        fused.items(),
        key=lambda item: item[1]["score"],
        reverse=True,
    )

    ranked_results = []

    for rank, (chunk_id, entry) in enumerate(
        sorted_results[:top_k],
        start=1,
    ):

        sources = entry["sources"]

        source = "+".join(
            method for method in ("DENSE", "SPARSE")
            if method in sources
        )

        ranked_results.append(
            RankedHit(
                chunk_id=chunk_id,
                fused_rank=rank,
                dense_rank=entry["dense_rank"],
                sparse_rank=entry["sparse_rank"],
                score=entry["score"],
                source=source,
                content=entry["content"],
                metadata=entry["metadata"],
            )
        )

    logger.info(
        "RRF fusion completed. Dense: %s | Sparse: %s | Unique: %s | Returned: %s",
        len(dense_results),
        len(sparse_results),
        len(fused),
        len(ranked_results),
    )

    return ranked_results