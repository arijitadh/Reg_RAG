
# structure_detector.py

import re
import logging
import unicodedata
from src.models.document import PageRecord
from src.models.section import StructuralMarker


logger = logging.getLogger(__name__)


class StructureDetector:

    def __init__(self):

        # Article headings, e.g. Article (1): Definitions
        self.article_pattern = re.compile(
            #r"^\s*Article\s*\(?(\d+[A-Za-z]?)\)?\s*[:.\-]?\s*(.*)$",
            r"^\s*Article\s*\(?(\d+[A-Za-z]?)\)?\s*:\s*(.+?)\s*$", # new pattern to ensure a colon is present after the article number
            re.IGNORECASE
        )

        # Numbered clauses, e.g. 1.1 Bank or 1.1.1
        self.clause_pattern = re.compile(
            r"^\s*(\d+(?:\.\d+)+)\s+(.+)$"
        )

        # Part and chapter headings
        self.part_pattern = re.compile(
            r"^\s*Part\s+([IVXLCDM]+|\d+)\s*[:.\-]?\s*(.*)$",
            re.IGNORECASE
        )

        self.chapter_pattern = re.compile(
            r"^\s*Chapter\s+([IVXLCDM]+|\d+)\s*[:.\-]?\s*(.*)$",
            re.IGNORECASE
        )

        # Section headings
        self.section_pattern = re.compile(
            r"^\s*Section\s+(\d+(?:\.\d+)*)\s*[:.\-]?\s*(.*)$",
            re.IGNORECASE
        )

        # Annex and appendix headings
        self.annex_pattern = re.compile(
            r"^\s*Annex\s+([A-Z0-9]+)\s*[:.\-]?\s*(.*)$",
            re.IGNORECASE
        )

        self.appendix_pattern = re.compile(
            r"^\s*Appendix\s+([A-Z0-9]+)\s*[:.\-]?\s*(.*)$",
            re.IGNORECASE
        )

        # Table headings
        self.table_pattern = re.compile(
            r"^\s*Table\s+(\d+(?:\.\d+)*)\s*[:.\-]?\s*(.*)$",
            re.IGNORECASE
        )

    def detect(self, pages: list[PageRecord]) -> list[StructuralMarker]:

        markers = []

        for page in pages:

            # Use PDF page-level records to preserve citation provenance.
            if page.page_number is None:
                continue

            lines = page.raw_text.splitlines()

            # Avoid detecting Article references from the table of contents.
            is_contents_page = self._is_contents_page(lines)

            if is_contents_page:
                logger.info(
                    "Skipping contents page: %s, page %s",
                    page.source_filename,
                    page.page_number
                )
                continue

            for line_number, line in enumerate(lines, start=1):

                #clean_line = line.strip()
                clean_line = self._normalize_line(line)

                if not clean_line:
                    continue

                marker = self._match_line(
                    page=page,
                    line_number=line_number,
                    line=clean_line
                )

                if marker:
                    markers.append(marker)

        logger.info(
            "Structure detection completed. Markers found: %s",
            len(markers)
        )

        return markers

    def _match_line(
        self,
        page: PageRecord,
        line_number: int,
        line: str
    ) -> StructuralMarker | None:

        patterns = [
            ("ARTICLE", self.article_pattern),
            ("PART", self.part_pattern),
            ("CHAPTER", self.chapter_pattern),
            ("SECTION", self.section_pattern),
            ("ANNEX", self.annex_pattern),
            ("APPENDIX", self.appendix_pattern),
            ("TABLE", self.table_pattern),
            ("CLAUSE", self.clause_pattern)
        ]

        for marker_type, pattern in patterns:

            match = pattern.match(line)

            if not match:
                continue

            number = match.group(1)
            title = match.group(2).strip() or None

            # A numbered clause with three or more levels is a subclause.
            if marker_type == "CLAUSE" and number.count(".") >= 2:
                marker_type = "SUBCLAUSE"

            return StructuralMarker(
                document_id=page.document_id,
                source_filename=page.source_filename,
                marker_type=marker_type,
                number=number,
                title=title,
                page_number=page.page_number,
                line_number=line_number,
                original_line=line
            )

        return None

    # structure_detector.py (newlyadded method to identify contents pages)

    @staticmethod
    def _is_contents_page(lines: list[str]) -> bool:
        """Identify contents pages to prevent TOC entries becoming provisions."""

        for line in lines:
            normalized = line.strip().casefold()

            if normalized in {"contents", "table of contents"}:
                return True

        return False

    # structure_detector.py 
    # newly added method to normalize lines by removing Unicode formatting controls

    @staticmethod
    def _normalize_line(line: str) -> str:
        """Remove Unicode formatting controls before structural matching."""

        line = unicodedata.normalize("NFKC", line)

        # Remove invisible formatting characters, including bidirectional controls.
        line = "".join(
            char for char in line
            if unicodedata.category(char) != "Cf"
        )

        return line.strip()