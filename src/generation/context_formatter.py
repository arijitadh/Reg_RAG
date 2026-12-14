
# context_formatter.py

import logging

from src.models.context import ContextEvidence

logger = logging.getLogger(__name__)


class ContextFormatter:
    """Formats selected regulatory evidence for LLM consumption."""

    def format(self, evidence: list[ContextEvidence]) -> str:

        if not evidence:
            logger.warning("No evidence available for formatting.")
            return "NO REGULATORY EVIDENCE AVAILABLE."

        sections = ["REGULATORY EVIDENCE"]

        for item in evidence:

            # Prepare source reference.
            source = item.source_filename or "Unknown source"

            # Prepare article and clause references.
            article = item.article_number or "Not specified"
            clause = item.clause_number or "Not specified"

            # Prefer explicit source pages.
            if item.source_pages:
                pages = ", ".join(str(page) for page in item.source_pages)
            elif item.page_start is not None:
                end_page = item.page_end or item.page_start
                pages = (
                    str(item.page_start)
                    if item.page_start == end_page
                    else f"{item.page_start}-{end_page}"
                )
            else:
                pages = "Not specified"

            # Preserve the original regulatory passage.
            section = (
                f"\n[{item.evidence_id}]\n"
                f"Source: {source}\n"
                f"Article: {article}\n"
                f"Clause: {clause}\n"
                f"Page(s): {pages}\n"
                f"Content:\n{item.content.strip()}\n"
            )

            sections.append(section)

        formatted_context = "\n".join(sections)

        logger.info(
            "Context formatting completed. Evidence passages: %s",
            len(evidence),
        )

        return formatted_context