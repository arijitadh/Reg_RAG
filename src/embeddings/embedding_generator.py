
# embedding_generator.py

from typing import Sequence
import logging
import numpy as np
from sentence_transformers import SentenceTransformer

from src.models.chunk import Chunk

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """
    Generates dense vector embeddings for regulatory chunks.

    Original chunk content remains unchanged. Contextual information
    is added only to the text passed to the embedding model.
    """

    QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "

    def __init__(
        self,
        model_name: str = "BAAI/bge-small-en-v1.5",
        device: str = "cpu",
        batch_size: int = 8
    ):
        self.model_name = model_name
        self.device = device
        self.batch_size = batch_size

        logger.info("Loading embedding model: %s", model_name)

        self.model = SentenceTransformer(
            model_name,
            device=device
        )

        self.embedding_dimension = self.model.get_sentence_embedding_dimension()
        self.max_sequence_length = self.model.max_seq_length

        if self.embedding_dimension != 384:
            raise ValueError(
                f"Unexpected embedding dimension: {self.embedding_dimension}"
            )

        logger.info(
            "Embedding model loaded. Dimensions: %s | Max sequence length: %s | Device: %s",
            self.embedding_dimension,
            self.max_sequence_length,
            self.device
        )

    @staticmethod
    def build_embedding_text(chunk: Chunk) -> str:
        """
        Adds regulatory context to the chunk before embedding.

        This does not modify chunk.content, which remains the
        original evidence text used later for retrieval and citations.
        """

        context = [
            f"Document: {chunk.source_filename}"
        ]

        if chunk.article_number:
            article = f"Article {chunk.article_number}"

            if chunk.article_title:
                article += f": {chunk.article_title}"

            context.append(article)

        if chunk.clause_number:
            context.append(f"Clause: {chunk.clause_number}")

        if chunk.parent_path:
            context.append(
                "Section hierarchy: " + " > ".join(chunk.parent_path)
            )

        context.append(f"Passage: {chunk.content}")

        return "\n".join(context)

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        """
        Converts a list of texts into normalised dense vectors.
        """

        if not texts:
            raise ValueError("Cannot generate embeddings for an empty text list.")

        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Embedding input contains empty or invalid text.")

        embeddings = self.model.encode(
            list(texts),
            batch_size=self.batch_size,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        embeddings = np.asarray(embeddings, dtype=np.float32)

        if embeddings.ndim != 2:
            raise ValueError("Embedding output must be a two-dimensional array.")

        if embeddings.shape[1] != self.embedding_dimension:
            raise ValueError(
                f"Expected {self.embedding_dimension} dimensions, "
                f"received {embeddings.shape[1]}."
            )

        if not np.isfinite(embeddings).all():
            raise ValueError("Embedding output contains invalid numerical values.")

        return embeddings

    def embed_chunks(self, chunks: Sequence[Chunk]) -> np.ndarray:
        """
        Generates embeddings for regulatory chunks in their supplied order.
        """

        if not chunks:
            raise ValueError("No chunks supplied for embedding.")

        embedding_texts = [
            self.build_embedding_text(chunk)
            for chunk in chunks
        ]

        logger.info("Generating embeddings for %s chunks.", len(chunks))

        embeddings = self.embed_texts(embedding_texts)

        logger.info(
            "Embedding generation completed. Shape: %s",
            embeddings.shape
        )

        return embeddings

    def embed_query(self, query: str) -> np.ndarray:
        """
        Generates a query vector using the BGE retrieval instruction.
        """

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        instructed_query = self.QUERY_INSTRUCTION + query.strip()

        return self.embed_texts([instructed_query])[0]