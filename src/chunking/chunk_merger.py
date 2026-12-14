
# chunk_merger.py

import logging
import re

from src.models.chunk import Chunk

logger = logging.getLogger(__name__)


class ChunkMerger:
    """
    Combines short, structurally related regulatory chunks.

    Merging is restricted to consecutive sibling clauses belonging
    to the same document and Article.
    """

    def __init__(
        self,
        min_tokens: int = 100,
        max_tokens: int = 450
    ):

        if min_tokens <= 0 or max_tokens <= 0:
            raise ValueError("Chunk sizes must be positive.")

        if min_tokens > max_tokens:
            raise ValueError("Minimum size cannot exceed maximum size.")

        self.min_tokens = min_tokens
        self.max_tokens = max_tokens

    def merge_chunks(self, chunks: list[Chunk]) -> list[Chunk]:

        # Sort chunks by their existing document sequence.
        sorted_chunks = sorted(
            chunks,
            key=lambda chunk: (chunk.document_id, chunk.chunk_index)
        )

        merged_chunks = []
        current_group = []

        for chunk in sorted_chunks:

            if not current_group:
                current_group = [chunk]
                continue

            previous = current_group[-1]

            if self._can_merge(previous, chunk, current_group):

                current_group.append(chunk)

            else:

                merged_chunks.append(
                    self._create_merged_chunk(current_group)
                )

                current_group = [chunk]

        # Process the final group.
        if current_group:

            merged_chunks.append(
                self._create_merged_chunk(current_group)
            )

        # Reassign sequential indexes per document.
        self._reindex_chunks(merged_chunks)

        logger.info(
            "Chunk merging completed. Input: %s | Output: %s",
            len(chunks),
            len(merged_chunks)
        )

        return merged_chunks

    def _can_merge(
        self,
        previous: Chunk,
        current: Chunk,
        current_group: list[Chunk]
    ) -> bool:

        # Only atomic chunks are eligible.
        if previous.chunk_type != "ATOMIC" or current.chunk_type != "ATOMIC":
            return False

        # Document boundaries must be preserved.
        if previous.document_id != current.document_id:
            return False

        # Article boundaries must be preserved.
        if previous.article_number != current.article_number:
            return False

        # Both chunks must have the same structural parent.
        if self._parent_path(previous) != self._parent_path(current):
            return False

        # Both chunks must represent numbered clauses.
        if not previous.clause_number or not current.clause_number:
            return False

        # Only consecutive numbered clauses are considered.
        if not self._are_consecutive(
            previous.clause_number,
            current.clause_number
        ):
            return False

        # Both clauses must be below the configured minimum.
        if previous.token_count >= self.min_tokens:
            return False

        if current.token_count >= self.min_tokens:
            return False

        # Calculate combined size, accounting for separator tokens.
        combined_tokens = (
            sum(chunk.token_count for chunk in current_group)
            + current.token_count
        )

        if combined_tokens > self.max_tokens:
            return False

        return True

    @staticmethod
    def _parent_path(chunk: Chunk) -> tuple[str, ...]:
        """
        Remove the current clause from the path to identify its parent.
        """

        return tuple(chunk.parent_path[:-1])

    @staticmethod
    def _are_consecutive(first: str, second: str) -> bool:
        """
        Check whether two clauses are consecutive siblings.

        Examples:
        2.1 -> 2.2: True
        2.1 -> 2.3: False
        2.3.1 -> 2.3.2: True
        2.3.1 -> 2.4.1: False
        """

        first_parts = first.split(".")
        second_parts = second.split(".")

        if len(first_parts) != len(second_parts):
            return False

        if first_parts[:-1] != second_parts[:-1]:
            return False

        try:
            return int(second_parts[-1]) == int(first_parts[-1]) + 1
        except ValueError:
            return False

    def _create_merged_chunk(self, group: list[Chunk]) -> Chunk:

        # A single chunk does not require merging.
        if len(group) == 1:
            return group[0]

        first = group[0]

        # Preserve each original provision and its numbering.
        merged_content = "\n\n".join(
            f"[Clause {chunk.clause_number}]\n{chunk.content}"
            for chunk in group
        )

        # Collect all original structural node references.
        source_node_ids = []

        for chunk in group:
            if chunk.source_node_ids:
                source_node_ids.extend(chunk.source_node_ids)
            elif chunk.source_node_id:
                source_node_ids.append(chunk.source_node_id)

        # Remove duplicate node references while preserving order.
        source_node_ids = list(dict.fromkeys(source_node_ids))

        # Preserve all original PDF page references.
        source_pages = sorted({
            page
            for chunk in group
            for page in chunk.source_pages
        })

        # Use the first clause's ID as the composite chunk base.
        chunk_id = (
            f"{first.document_id}_"
            f"ART{first.article_number}_"
            f"COMPOSITE_{group[0].clause_number}_"
            f"{group[-1].clause_number}"
        )

        return first.model_copy(
            update={
                "chunk_id": chunk_id,
                "source_node_id": None,
                "source_node_ids": source_node_ids,
                "clause_number": None,
                "chunk_type": "COMPOSITE",
                "content": merged_content,
                "page_start": min(source_pages) if source_pages else None,
                "page_end": max(source_pages) if source_pages else None,
                "source_pages": source_pages,
                "token_count": self._count_tokens(merged_content)
            }
        )

    @staticmethod
    def _count_tokens(text: str) -> int:
        """Approximate token count using words and punctuation."""

        return len(
            re.findall(r"\w+|[^\w\s]", text, re.UNICODE)
        )

    @staticmethod
    def _reindex_chunks(chunks: list[Chunk]) -> None:

        document_indexes = {}

        for chunk in chunks:

            document_id = chunk.document_id
            chunk.chunk_index = document_indexes.get(document_id, 0)

            document_indexes[document_id] = chunk.chunk_index + 1