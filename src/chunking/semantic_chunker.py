
# semantic_chunker.py

import logging
import re

from src.models.chunk import Chunk

logger = logging.getLogger(__name__)


class SemanticChunker:
    """
    Subdivides oversized structural chunks using sentence boundaries.

    The chunker preserves regulatory metadata and source provenance.
    It does not use embedding-based semantic similarity.
    """

    def __init__(
        self,
        target_tokens: int = 350,
        max_tokens: int = 450,
        overlap_tokens: int = 40
    ):

        if target_tokens <= 0 or max_tokens <= 0:
            raise ValueError("Chunk sizes must be positive.")

        if target_tokens > max_tokens:
            raise ValueError("Target size cannot exceed maximum size.")

        if overlap_tokens < 0 or overlap_tokens >= max_tokens:
            raise ValueError("Overlap must be non-negative and smaller than maximum size.")

        self.target_tokens = target_tokens
        self.max_tokens = max_tokens
        self.overlap_tokens = overlap_tokens

    def create_chunks(self, chunks: list[Chunk]) -> list[Chunk]:

        output_chunks = []

        # Process each structural chunk independently.
        for chunk in chunks:

            actual_tokens = self._count_tokens(chunk.content)

            # Preserve chunks that are already within the maximum size.
            if actual_tokens <= self.max_tokens:

                chunk.token_count = actual_tokens
                output_chunks.append(chunk)
                continue

            # Subdivide oversized chunks.
            segments = self._split_content(chunk.content)

            if len(segments) <= 1:

                logger.warning(
                    "Could not subdivide oversized chunk: %s",
                    chunk.chunk_id
                )

                chunk.token_count = actual_tokens
                output_chunks.append(chunk)
                continue

            # Create new semantic chunks.
            for segment_index, segment in enumerate(segments, start=1):

                semantic_chunk = chunk.model_copy(
                    update={
                        "chunk_id": (
                            f"{chunk.chunk_id}_SEM_{segment_index:02d}"
                        ),
                        "chunk_type": "SEMANTIC",
                        "content": segment,
                        "token_count": self._count_tokens(segment),
                        "chunking_version": chunk.chunking_version
                    }
                )

                output_chunks.append(semantic_chunk)

            logger.info(
                "Chunk subdivided: %s | Original tokens: %s | New chunks: %s",
                chunk.chunk_id,
                actual_tokens,
                len(segments)
            )

        # Reassign sequential indexes separately for each document.
        document_indexes = {}

        for chunk in output_chunks:

            document_id = chunk.document_id
            chunk.chunk_index = document_indexes.get(document_id, 0)

            document_indexes[document_id] = chunk.chunk_index + 1

        logger.info(
            "Semantic chunking completed. Total chunks: %s",
            len(output_chunks)
        )

        return output_chunks

    def _split_content(self, content: str) -> list[str]:
        """
        Split text into sentence-based segments.

        Paragraph boundaries are retained wherever possible.
        """

        sentences = self._split_sentences(content)

        if not sentences:
            return [content.strip()] if content.strip() else []

        segments = []
        current_sentences = []
        current_tokens = 0

        for sentence in sentences:

            sentence_tokens = self._count_tokens(sentence)

            # A single oversized sentence cannot be safely divided
            # without potentially damaging its regulatory meaning.
            if sentence_tokens > self.max_tokens:

                if current_sentences:
                    segments.append(
                        "\n\n".join(current_sentences)
                    )

                    current_sentences = []
                    current_tokens = 0

                logger.warning(
                    "Individual sentence exceeds maximum chunk size: %s tokens",
                    sentence_tokens
                )

                segments.append(sentence)
                continue

            # Close the current segment before exceeding the target size.
            if (
                current_sentences
                and current_tokens + sentence_tokens > self.target_tokens
            ):

                segments.append(
                    "\n\n".join(current_sentences)
                )

                # Retain limited context from the preceding segment.
                current_sentences, current_tokens = self._create_overlap(
                    current_sentences
                )

            # If overlap leaves insufficient room, close that segment.
            if (
                current_sentences
                and current_tokens + sentence_tokens > self.max_tokens
            ):

                segments.append(
                    "\n\n".join(current_sentences)
                )

                current_sentences = []
                current_tokens = 0

            current_sentences.append(sentence)
            current_tokens += sentence_tokens

        if current_sentences:

            segments.append(
                "\n\n".join(current_sentences)
            )

        return [segment.strip() for segment in segments if segment.strip()]

    def _create_overlap(
        self,
        sentences: list[str]
    ) -> tuple[list[str], int]:
        """
        Retain complete trailing sentences within the overlap budget.
        """

        overlap_sentences = []
        overlap_tokens = 0

        for sentence in reversed(sentences):

            sentence_tokens = self._count_tokens(sentence)

            if overlap_tokens + sentence_tokens > self.overlap_tokens:
                break

            overlap_sentences.insert(0, sentence)
            overlap_tokens += sentence_tokens

        return overlap_sentences, overlap_tokens

    @staticmethod
    def _split_sentences(content: str) -> list[str]:
        """
        Split paragraphs into sentences while retaining paragraph text.

        This is a lightweight rule-based sentence splitter.
        """

        paragraphs = re.split(r"\n\s*\n", content.strip())

        sentences = []

        for paragraph in paragraphs:

            paragraph = paragraph.strip()

            if not paragraph:
                continue

            # Split after sentence-ending punctuation.
            parts = re.split(
                r'(?<=[.!?])\s+(?=[A-Z0-9"“(\[])',
                paragraph
            )

            sentences.extend(
                part.strip()
                for part in parts
                if part.strip()
            )

        return sentences

    @staticmethod
    def _count_tokens(text: str) -> int:
        """
        Approximate token count using words and punctuation.

        Replace with a model-compatible tokenizer before production.
        """

        return len(
            re.findall(r"\w+|[^\w\s]", text, re.UNICODE)
        )