
# dense_retriever.py

import logging
import time
from typing import Optional

from src.embeddings.embedding_generator import EmbeddingGenerator
from src.indexing.chroma_index import ChromaIndex
from src.models.retrieval_result import SearchHit

logger = logging.getLogger(__name__)


class DenseRetriever:
    """
    Performs semantic retrieval using BGE embeddings and ChromaDB.
    """

    def __init__(
        self,
        embedding_generator: EmbeddingGenerator,
        dense_index: ChromaIndex,
        top_k: int = 15
    ):
        self.embedding_generator = embedding_generator
        self.dense_index = dense_index
        self.top_k = top_k

    def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        document_id: Optional[str] = None
    ) -> list[SearchHit]:
        """
        Retrieves the most semantically relevant regulatory chunks.

        Args:
            query: User's natural-language question.
            top_k: Number of results to return.
            document_id: Optional document-level search filter.

        Returns:
            Ranked list of SearchHit objects.
        """

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        result_limit = top_k or self.top_k if top_k is not None else self.top_k # new line added to handle the case when top_k is None and self.top_k is also None

        if result_limit < 1:
            raise ValueError("top_k must be greater than zero.")

        start_time = time.perf_counter()

        # Step 1: Convert the question into a normalised embedding.
        query_embedding = self.embedding_generator.embed_query(query)

        # Step 2: Search ChromaDB.
        raw_results = self.dense_index.search(
            query_embedding=query_embedding,
            top_k=result_limit,
            document_id=document_id
        )

        # Step 3: Convert ChromaDB's nested result structure
        # into our standard SearchHit model.
        hits = []

        ids = raw_results["ids"][0]
        documents = raw_results["documents"][0]
        metadatas = raw_results["metadatas"][0]
        distances = raw_results["distances"][0]

        for rank, (chunk_id, content, metadata, distance) in enumerate(
            zip(ids, documents, metadatas, distances),
            start=1
        ):

            # ChromaDB returns cosine distance.
            # Convert it into cosine similarity for easier interpretation.
            similarity = 1.0 - float(distance)

            hit = SearchHit(
                chunk_id=chunk_id,
                rank=rank,
                score=similarity,
                method="DENSE",
                content=content,
                metadata=metadata
            )

            hits.append(hit)

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        logger.info(
            "Dense retrieval completed. Results: %s | Duration: %.2f ms",
            len(hits),
            elapsed_ms
        )

        return hits