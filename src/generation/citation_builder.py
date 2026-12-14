
# citation_builder.py

import re
from typing import Any

from src.models.context import AssembledContext


class CitationBuilder:
    """Builds authoritative citations from evidence referenced in an answer."""

    # Recognise evidence identifiers with or without square brackets.
    CITATION_PATTERN = re.compile(r"\[?(EVIDENCE_\d+)\]?")

    @staticmethod
    def _build_evidence_record(evidence) -> dict:
        """Build a consistent evidence metadata record."""

        return {
            "evidence_id": evidence.evidence_id,
            "chunk_id": evidence.chunk_id,
            "source_filename": evidence.source_filename,
            "document_id": evidence.document_id,
            "article_number": evidence.article_number,
            "article_title": evidence.article_title,
            "clause_number": evidence.clause_number,
            "page_start": evidence.page_start,
            "page_end": evidence.page_end,
            "source_pages": evidence.source_pages,
            "content": evidence.content
        }

    def build(self, answer: str, context: AssembledContext) -> dict[str, Any]:
        """Extract citations and resolve them against available evidence."""

        if not answer or not answer.strip():
            raise ValueError("Answer cannot be empty.")

        # Build lookup of evidence supplied to the LLM.
        evidence_lookup = {
            item.evidence_id: item
            for item in context.evidence
        }

        # Extract evidence identifiers in order of appearance.
        extracted_ids = self.CITATION_PATTERN.findall(answer)

        # Remove duplicates while preserving order.
        cited_ids = list(dict.fromkeys(extracted_ids))

        citations = []
        unknown_ids = []

        # Resolve explicitly cited identifiers.
        for evidence_id in cited_ids:
            evidence = evidence_lookup.get(evidence_id)

            if evidence is None:
                unknown_ids.append(evidence_id)
                continue

            citations.append(self._build_evidence_record(evidence))

        # Identify evidence not explicitly cited by the LLM.
        uncited_ids = [
            item.evidence_id
            for item in context.evidence
            if item.evidence_id not in cited_ids
        ]

        # Preserve all supplied evidence as supporting evidence.
        supporting_evidence = [
            self._build_evidence_record(item)
            for item in context.evidence
        ]

        warnings = []

        if unknown_ids:
            warnings.append(
                f"Unknown evidence identifiers: {', '.join(unknown_ids)}"
            )

        if not cited_ids:
            warnings.append(
                "The LLM did not provide explicit evidence citations. "
                "Retrieved passages are available as supporting evidence "
                "but cannot be attributed to individual claims."
            )

        citation_status = (
            "EXPLICIT_CITATIONS"
            if citations
            else "NO_EXPLICIT_CITATIONS"
        )

        return {
            "answer": answer,
            "citations": citations,
            "supporting_evidence": supporting_evidence,
            "citation_status": citation_status,
            "unknown_evidence_ids": unknown_ids,
            "uncited_evidence_ids": uncited_ids,
            "warnings": warnings
        }

# new version of citation_builder.py above with _build_evidence_record method added to CitationBuilder class.
# old version of citation_builder.py below without that method.
