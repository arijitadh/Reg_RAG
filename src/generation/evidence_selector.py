
# evidence_selector.py

import ast
import logging
from typing import Optional

from src.models.context import ContextEvidence
from src.models.retrieval_result import RankedHit

logger = logging.getLogger(__name__)


class EvidenceSelector:
    """Selects and validates evidence from reranked retrieval results."""

    def __init__(self, max_evidence: int = 5):
        if max_evidence < 1:
            raise ValueError("max_evidence must be greater than zero.")

        self.max_evidence = max_evidence

    @staticmethod
    def _normalise_source_pages(value) -> list[int]:
        """Convert stored page metadata into a list of integers."""

        if value is None:
            return []

        # Already in the expected format.
        if isinstance(value, (list, tuple)):
            pages = value

        # ChromaDB may return a string representation of a list.
        elif isinstance(value, str):
            try:
                parsed = ast.literal_eval(value)
                pages = parsed if isinstance(parsed, (list, tuple)) else [parsed]

            except (ValueError, SyntaxError):
                logger.warning("Unable to parse source_pages metadata: %s", value)
                return []

        else:
            pages = [value]

        # Retain valid page numbers only.
        result = []

        for page in pages:
            try:
                page_number = int(page)

                if page_number > 0 and page_number not in result:
                    result.append(page_number)

            except (ValueError, TypeError):
                continue

        return result

    def select(
        self,
        candidates: list[RankedHit],
        max_evidence: Optional[int] = None,
    ) -> list[ContextEvidence]:

        limit = self.max_evidence if max_evidence is None else max_evidence

        if limit < 1:
            raise ValueError("max_evidence must be greater than zero.")

        if not candidates:
            logger.warning("No retrieval candidates available.")
            return []

        selected = []
        seen_chunks = set()

        for candidate in candidates:

            # Reject candidates without usable evidence.
            if not candidate.content or not candidate.content.strip():
                continue

            if not candidate.chunk_id:
                continue

            # Avoid duplicate chunks.
            if candidate.chunk_id in seen_chunks:
                continue

            metadata = candidate.metadata or {}

            source_filename = metadata.get("source_filename")

            if not source_filename:
                source_filename = metadata.get("source_file", "Unknown source")

            # Normalise page provenance before Pydantic validation.
            source_pages = self._normalise_source_pages(
                metadata.get("source_pages")
            )

            evidence = ContextEvidence(
                evidence_id=f"EVIDENCE_{len(selected) + 1:03d}",
                chunk_id=candidate.chunk_id,
                content=candidate.content,
                source_filename=source_filename,
                document_id=metadata.get("document_id"),
                article_number=metadata.get("article_number"),
                article_title=metadata.get("article_title"),
                clause_number=metadata.get("clause_number"),
                page_start=metadata.get("page_start"),
                page_end=metadata.get("page_end"),
                source_pages=source_pages,
                rerank_rank=candidate.rerank_rank,
                rerank_score=candidate.rerank_score,
                fused_rank=candidate.fused_rank,
                source=candidate.source,
                metadata=metadata,
            )

            selected.append(evidence)
            seen_chunks.add(candidate.chunk_id)

            if len(selected) >= limit:
                break

        logger.info(
            "Evidence selection completed. Candidates: %s | Selected: %s",
            len(candidates), len(selected),
        )

        return selected

# new version of evidence_selector.py above with _normalise_source_pages method added to EvidenceSelector class.
# old version of evidence_selector.py below without that method.
''' 
# evidence_selector.py

import logging
from typing import Optional

from src.models.context import ContextEvidence
from src.models.retrieval_result import RankedHit

logger = logging.getLogger(__name__)


class EvidenceSelector:
    """Selects and validates evidence from reranked retrieval results."""

    def __init__(self, max_evidence: int = 5):
        if max_evidence < 1:
            raise ValueError("max_evidence must be greater than zero.")

        self.max_evidence = max_evidence

    def select(
        self,
        candidates: list[RankedHit],
        max_evidence: Optional[int] = None,
    ) -> list[ContextEvidence]:

        limit = self.max_evidence if max_evidence is None else max_evidence

        if limit < 1:
            raise ValueError("max_evidence must be greater than zero.")

        if not candidates:
            logger.warning("No retrieval candidates available.")
            return []

        selected = []
        seen_chunks = set()

        for candidate in candidates:

            # Reject candidates without usable evidence.
            if not candidate.content or not candidate.content.strip():
                continue

            if not candidate.chunk_id:
                continue

            # Avoid selecting the same chunk more than once.
            if candidate.chunk_id in seen_chunks:
                continue

            metadata = candidate.metadata or {}

            # Extract source information from retrieval metadata.
            source_filename = metadata.get("source_filename")

            if not source_filename:
                source_filename = metadata.get("source_file", "Unknown source")

            evidence = ContextEvidence(
                evidence_id=f"EVIDENCE_{len(selected) + 1:03d}",
                chunk_id=candidate.chunk_id,
                content=candidate.content,
                source_filename=source_filename,
                document_id=metadata.get("document_id"),
                article_number=metadata.get("article_number"),
                article_title=metadata.get("article_title"),
                clause_number=metadata.get("clause_number"),
                page_start=metadata.get("page_start"),
                page_end=metadata.get("page_end"),
                source_pages=metadata.get("source_pages", []),
                rerank_rank=candidate.rerank_rank,
                rerank_score=candidate.rerank_score,
                fused_rank=candidate.fused_rank,
                source=candidate.source,
                metadata=metadata,
            )

            selected.append(evidence)
            seen_chunks.add(candidate.chunk_id)

            if len(selected) >= limit:
                break

        logger.info(
            "Evidence selection completed. Candidates: %s | Selected: %s",
            len(candidates), len(selected),
        )

        return selected
        '''