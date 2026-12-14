
# overlap_manager.py

import logging
import re

from src.models.chunk import Chunk

logger = logging.getLogger(__name__)


class OverlapManager:
    """
    Optional component for managing contextual overlap between chunks.

    Overlap is restricted to chunks belonging to the same document,
    Article and structural provision.

    The original regulatory content is never modified.
    """

    def __init__(
        self,
        overlap_tokens: int = 40,
        enabled: bool = False
    ):

        if overlap_tokens < 0:
            raise ValueError("Overlap tokens cannot be negative.")

        self.overlap_tokens = overlap_tokens
        self.enabled = enabled

    def apply_overlap(self, chunks: list[Chunk]) -> list[Chunk]:

        if not self.enabled:
            logger.info("Overlap management disabled. Returning original chunks.")
            return chunks

        # Work on copies to avoid modifying original chunk objects.
        output_chunks = [
            chunk.model_copy(deep=True)
            for chunk in chunks
        ]

        # Group chunks by document.
        documents = {}

        for chunk in output_chunks:
            documents.setdefault(chunk.document_id, []).append(chunk)

        for document_chunks in documents.values():

            document_chunks.sort(key=lambda chunk: chunk.chunk_index)

            for index, chunk in enumerate(document_chunks):

                # Establish adjacent chunk references.
                if index > 0:

                    previous = document_chunks[index - 1]

                    chunk.previous_chunk_id = previous.chunk_id

                    if self._can_share_context(previous, chunk):
                        chunk.overlap_content = self._get_trailing_context(
                            previous.content
                        )

                if index < len(document_chunks) - 1:

                    next_chunk = document_chunks[index + 1]

                    chunk.next_chunk_id = next_chunk.chunk_id

        logger.info(
            "Overlap management completed. Chunks processed: %s",
            len(output_chunks)
        )

        return output_chunks

    @staticmethod
    def _can_share_context(
        previous: Chunk,
        current: Chunk
    ) -> bool:

        # Never share context across documents.
        if previous.document_id != current.document_id:
            return False

        # Never share context across Articles.
        if previous.article_number != current.article_number:
            return False

        # Both chunks must originate from the same structural node.
        if previous.source_node_id != current.source_node_id:
            return False

        # Only semantic subdivisions should receive sentence overlap.
        if (
            previous.chunk_type != "SEMANTIC"
            or current.chunk_type != "SEMANTIC"
        ):
            return False

        return True

    def _get_trailing_context(self, content: str) -> str:

        if self.overlap_tokens == 0:
            return ""

        # Split into sentences.
        sentences = re.split(
            r'(?<=[.!?])\s+',
            content.strip()
        )

        selected_sentences = []
        token_count = 0

        for sentence in reversed(sentences):

            sentence_tokens = self._count_tokens(sentence)

            if token_count + sentence_tokens > self.overlap_tokens:
                break

            selected_sentences.insert(0, sentence)
            token_count += sentence_tokens

        return " ".join(selected_sentences)

    @staticmethod
    def _count_tokens(text: str) -> int:

        # Approximate token count, consistent with other chunking modules.
        return len(
            re.findall(r"\w+|[^\w\s]", text, re.UNICODE)
        )