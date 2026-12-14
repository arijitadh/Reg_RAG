
# pdf_loader.py

import logging
import pymupdf

from pypdf import PdfReader

from src.ingestion.base_loader import BaseLoader
from src.models.document import Document, PageRecord

logger = logging.getLogger(__name__)


class PDFLoader(BaseLoader):

    def load(self, document: Document) -> list[PageRecord]:

        records = []

        # Open the PDF using PyMuPDF.
        pdf = pymupdf.open(document.source_path)

        try:
            # Process each page independently to preserve page provenance.
            for page_index, page in enumerate(pdf):

                text = page.get_text("text") or ""
                extraction_method = "pymupdf"

                # If PyMuPDF returns empty text, try pypdf for that page.
                if not text.strip():
                    try:
                        fallback_pdf = PdfReader(document.source_path)
                        text = fallback_pdf.pages[page_index].extract_text() or ""
                        extraction_method = "pypdf_fallback"
                    except Exception as error:
                        logger.warning("Fallback failed on page %d: %s", page_index + 1, error)

                record = PageRecord(
                    document_id=document.document_id,
                    source_filename=document.filename,
                    source_sha256=document.sha256,
                    page_number=page_index + 1,
                    raw_text=text,
                    extraction_method=extraction_method,
                    character_count=len(text)
                )

                records.append(record)

                logger.info("Extracted PDF page %d: %s characters", page_index + 1, len(text))

        finally:
            pdf.close()

        logger.info("PDF extraction completed: %s | Pages: %d", document.filename, len(records))

        return records