
# context_assembler.py

import logging

from src.models.context import AssembledContext
from src.models.retrieval_result import RankedHit
from src.generation.evidence_selector import EvidenceSelector
from src.generation.context_formatter import ContextFormatter

logger = logging.getLogger(__name__)


class ContextAssembler:
    """Coordinates evidence selection and context formatting."""

    def __init__(
        self,
        evidence_selector: EvidenceSelector,
        context_formatter: ContextFormatter,
    ):
        self.evidence_selector = evidence_selector
        self.context_formatter = context_formatter

    def assemble(
        self,
        query: str,
        candidates: list[RankedHit],
    ) -> AssembledContext:

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        # Select and validate regulatory evidence.
        evidence = self.evidence_selector.select(candidates)

        # Format selected evidence for the LLM.
        formatted_context = self.context_formatter.format(evidence)

        # Identify candidates that were not selected.
        selected_ids = {item.chunk_id for item in evidence}
        excluded_chunks = [
            item.chunk_id for item in candidates
            if item.chunk_id not in selected_ids
        ]

        # Record any source metadata limitations.
        warnings = [
            f"Source metadata incomplete for {item.chunk_id}."
            for item in evidence
            if item.source_filename == "Unknown source"
        ]

        result = AssembledContext(
            query=query,
            evidence=evidence,
            formatted_context=formatted_context,
            evidence_count=len(evidence),
            excluded_chunks=excluded_chunks,
            assembly_warnings=warnings,
        )

        logger.info(
            "Context assembly completed. Selected: %s | Excluded: %s",
            result.evidence_count,
            len(result.excluded_chunks),
        )

        return result