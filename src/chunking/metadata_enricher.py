
# metadata_enricher.py

import logging

from src.models.chunk import Chunk
from src.models.section import StructuralMarker

logger = logging.getLogger(__name__)


class MetadataEnricher:
    """
    Enriches and validates regulatory chunk metadata.

    Original StructuralMarker records are used as the authoritative
    reference for source filenames and structural identities.
    """

    def enrich(
        self,
        chunks: list[Chunk],
        markers: list[StructuralMarker]
    ) -> list[Chunk]:

        # Work on copies to preserve the original chunks.
        enriched_chunks = [
            chunk.model_copy(deep=True)
            for chunk in chunks
        ]

        # Create a lookup between structural node IDs and original markers.
        marker_lookup = self._build_marker_lookup(markers)

        enriched_count = 0
        warning_count = 0

        for chunk in enriched_chunks:

            source_node_ids = self._get_source_node_ids(chunk)

            source_markers = [
                marker_lookup[node_id]
                for node_id in source_node_ids
                if node_id in marker_lookup
            ]

            if not source_markers:

                logger.warning(
                    "No structural marker found for chunk: %s",
                    chunk.chunk_id
                )

                warning_count += 1
                continue

            # Verify that the markers belong to the same document.
            if any(
                marker.document_id != chunk.document_id
                for marker in source_markers
            ):

                logger.error(
                    "Document mismatch for chunk: %s",
                    chunk.chunk_id
                )

                warning_count += 1
                continue

            # Populate the original source filename.
            filenames = {
                marker.source_filename
                for marker in source_markers
            }

            if len(filenames) == 1:
                chunk.source_filename = filenames.pop()
            else:
                logger.warning(
                    "Multiple source filenames found for chunk: %s",
                    chunk.chunk_id
                )

            # Populate all represented clause numbers.
            clause_numbers = [
                marker.number
                for marker in source_markers
                if marker.marker_type in {"CLAUSE", "SUBCLAUSE"}
                and marker.number
            ]

            chunk.clause_numbers = list(
                dict.fromkeys(clause_numbers)
            )

            # Preserve the primary clause number for atomic and semantic chunks.
            if chunk.chunk_type in {"ATOMIC", "SEMANTIC"}:

                if chunk.clause_numbers:
                    chunk.clause_number = chunk.clause_numbers[0]

            # Preserve all available source page references.
            source_pages = set(chunk.source_pages)

            source_pages.update(
                marker.page_number
                for marker in source_markers
                if marker.page_number is not None
            )

            chunk.source_pages = sorted(source_pages)

            if chunk.source_pages:
                chunk.page_start = min(chunk.source_pages)
                chunk.page_end = max(chunk.source_pages)

            # Validate existing regulatory metadata.
            self._validate_chunk_metadata(chunk, source_markers)

            enriched_count += 1

        logger.info(
            "Metadata enrichment completed. "
            "Enriched: %s | Warnings: %s",
            enriched_count,
            warning_count
        )

        return enriched_chunks

    @staticmethod
    def _build_marker_lookup(
        markers: list[StructuralMarker]
    ) -> dict[str, StructuralMarker]:

        marker_lookup = {}

        for marker in markers:

            # This ID format must remain consistent with hierarchy_builder.py.
            location = (
                f"P{marker.page_number or 0}_L{marker.line_number}"
            )

            node_id = (
                f"{marker.document_id}_"
                f"{marker.marker_type}_"
                f"{marker.number or 'UNNUMBERED'}_"
                f"{location}"
            )

            marker_lookup[node_id] = marker

        return marker_lookup

    @staticmethod
    def _get_source_node_ids(chunk: Chunk) -> list[str]:

        if chunk.source_node_ids:
            return chunk.source_node_ids

        if chunk.source_node_id:
            return [chunk.source_node_id]

        return []

    @staticmethod
    def _validate_chunk_metadata(
        chunk: Chunk,
        markers: list[StructuralMarker]
    ) -> None:

        # Check that the Article context agrees with the source structure.
        article_markers = [
            marker
            for marker in markers
            if marker.marker_type == "ARTICLE"
        ]

        if article_markers:

            source_article_numbers = {
                marker.number
                for marker in article_markers
            }

            if (
                chunk.article_number
                and chunk.article_number not in source_article_numbers
            ):

                logger.warning(
                    "Article metadata mismatch for chunk: %s",
                    chunk.chunk_id
                )

        # Check that the chunk has usable source provenance.
        if not chunk.source_filename:

            logger.warning(
                "Missing source filename for chunk: %s",
                chunk.chunk_id
            )

        if not chunk.source_pages:

            logger.warning(
                "Missing source page references for chunk: %s",
                chunk.chunk_id
            )