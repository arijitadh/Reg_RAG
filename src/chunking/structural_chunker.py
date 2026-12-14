
# structural_chunker.py

import logging
import re

from src.models.section import SectionNode
from src.models.chunk import Chunk

logger = logging.getLogger(__name__)


class StructuralChunker:
    """
    Converts regulatory hierarchy nodes into atomic regulatory chunks.

    Design principles:
    1. Preserve regulatory numbering and hierarchy.
    2. Create chunks from direct node content.
    3. Avoid duplicating content from child nodes.
    4. Preserve source document and PDF page provenance.
    5. Leave oversized provisions for semantic subdivision.
    """

    def __init__(self, chunking_version: str = "1.0.0"):

        self.chunking_version = chunking_version

        # Structural node types that can produce retrieval chunks.
        self.chunkable_types = {
            "ARTICLE",
            "SECTION",
            "CLAUSE",
            "SUBCLAUSE",
            "ANNEX",
            "APPENDIX",
            "TABLE"
        }

    def create_chunks(
        self,
        document_trees: list[SectionNode]
    ) -> list[Chunk]:

        chunks = []

        # Maintain a separate sequence for each document.
        document_indexes = {}

        for root in document_trees:

            document_id = root.document_id
            document_indexes[document_id] = 0

            self._process_node(
                node=root,
                chunks=chunks,
                document_indexes=document_indexes,
                current_article_number=None,
                current_article_title=None
            )

        logger.info(
            "Structural chunking completed. Chunks generated: %s",
            len(chunks)
        )

        return chunks

    def _process_node(
        self,
        node: SectionNode,
        chunks: list[Chunk],
        document_indexes: dict,
        current_article_number: str | None,
        current_article_title: str | None
    ) -> None:

        # Update article context when an Article node is encountered.
        if node.node_type == "ARTICLE":
            current_article_number = node.number
            current_article_title = node.title

        # Create a chunk only for eligible structural nodes.
        if node.node_type in self.chunkable_types:

            content = self._get_node_content(node)

            if content:

                document_id = node.document_id
                chunk_index = document_indexes[document_id]

                chunk = self._create_chunk(
                    node=node,
                    content=content,
                    chunk_index=chunk_index,
                    article_number=current_article_number,
                    article_title=current_article_title
                )

                chunks.append(chunk)

                document_indexes[document_id] += 1

        # Process child nodes while retaining their article context.
        for child in node.children:

            self._process_node(
                node=child,
                chunks=chunks,
                document_indexes=document_indexes,
                current_article_number=current_article_number,
                current_article_title=current_article_title
            )

    @staticmethod
    def _get_node_content(node: SectionNode) -> str:
        """
        Prefer direct_content to avoid duplicating descendant content.

        The fallback to content is permitted only for leaf nodes.
        """

        if node.direct_content and node.direct_content.strip():
            return node.direct_content.strip()

        # A leaf node has no children, so its complete content
        # can safely be used as its own content.
        if not node.children and node.content and node.content.strip():
            return node.content.strip()

        return ""

    def _create_chunk(
        self,
        node: SectionNode,
        content: str,
        chunk_index: int,
        article_number: str | None,
        article_title: str | None
    ) -> Chunk:

        # Create a readable and unique chunk identifier.
        chunk_id = f"{node.node_id}_CHUNK_0"

        # Build a descriptive regulatory hierarchy path.
        parent_path = list(node.parent_path)

        if node.number:
            current_path = f"{node.node_type.title()} {node.number}"

            if node.title:
                current_path += f": {node.title}"

            parent_path.append(current_path)

        # Preserve source page references.
        source_pages = sorted(set(node.source_pages))

        # Include page boundaries if explicit page references are available.
        page_start = min(source_pages) if source_pages else node.page_start
        page_end = max(source_pages) if source_pages else node.page_end

        return Chunk(
            chunk_id=chunk_id,
            document_id=node.document_id,
            source_filename=self._get_source_filename(node),
            source_node_id=node.node_id,
            source_node_ids=[node.node_id],
            article_number=article_number,
            article_title=article_title,
            clause_number=(
                node.number
                if node.node_type in {"CLAUSE", "SUBCLAUSE"}
                else None
            ),
            parent_path=parent_path,
            chunk_type="ATOMIC",
            content=content,
            page_start=page_start,
            page_end=page_end,
            source_pages=source_pages,
            chunk_index=chunk_index,
            token_count=self._count_tokens(content),
            chunking_version=self.chunking_version
        )

    @staticmethod
    def _get_source_filename(node: SectionNode) -> str:
        """
        Obtain the source filename from the node or its descendants.

        SectionNode currently does not store source_filename.
        The document ID is used as a temporary fallback.
        """

        return node.document_id

    @staticmethod
    def _count_tokens(text: str) -> int:
        """
        Approximate token count using word and punctuation units.

        This is not a model-specific tokenizer. We will replace it
        with an actual tokenizer before embedding generation.
        """

        return len(re.findall(r"\w+|[^\w\s]", text, re.UNICODE))