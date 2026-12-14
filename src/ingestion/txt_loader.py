
# txt_loader.py

import logging

from src.ingestion.base_loader import BaseLoader
from src.models.document import Document, PageRecord

logger = logging.getLogger(__name__)


class TXTLoader(BaseLoader):

    def load(self, document: Document) -> list[PageRecord]:

        # Try common encodings in order, avoiding silent character loss.
        encodings = ["utf-8-sig", "utf-8", "cp1252"]

        text = None
        selected_encoding = None

        for encoding in encodings:
            try:
                with open(document.source_path, "r", encoding=encoding) as file:
                    text = file.read()
                selected_encoding = encoding
                break
            except UnicodeDecodeError:
                continue

        if text is None:
            raise UnicodeError(f"Unable to decode TXT file: {document.filename}")

        record = PageRecord(
            document_id=document.document_id,
            source_filename=document.filename,
            source_sha256=document.sha256,
            page_number=None,
            raw_text=text,
            extraction_method=f"txt_{selected_encoding}",
            character_count=len(text)
        )

        logger.info("TXT extraction completed: %s | Characters: %d", document.filename, len(text))

        return [record]

