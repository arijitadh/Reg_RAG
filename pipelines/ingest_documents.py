
# ingest_documents.py

import json
import logging
from pathlib import Path

from src.models.document import Document
from src.ingestion.file_discovery import discover_files
from src.ingestion.pdf_loader import PDFLoader
from src.ingestion.txt_loader import TXTLoader
from src.preprocessing.text_cleaner import clean_text
from src.preprocessing.quality_checks import assess_text_quality

from config.paths import EXTRACTED_DIR, CLEANED_DIR

logger = logging.getLogger(__name__)


# Select the appropriate extraction engine based on file extension.
def get_loader(file_format: str):

    loaders = {
        ".pdf": PDFLoader(),
        ".txt": TXTLoader()
    }

    loader = loaders.get(file_format)

    if loader is None:
        raise ValueError(f"Unsupported format: {file_format}")

    return loader


# Persist extracted and cleaned records as JSONL.
def save_records(records: list[dict], output_path: Path):

    with open(output_path, "w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


# Execute the complete ingestion workflow.
def run_ingestion():

    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)

    discovered_files = discover_files()

    for file_info in discovered_files:

        try:
            source_path = Path(file_info["source_path"])

            document = Document(
                document_id=source_path.stem,
                filename=file_info["filename"],
                source_path=file_info["source_path"],
                file_format=file_info["file_format"],
                sha256=file_info["sha256"]
            )

            loader = get_loader(document.file_format)

            extracted_records = loader.load(document)

            cleaned_records = []

            for record in extracted_records:

                # Preserve the original extracted text separately.
                raw_record = record.model_dump()

                # Create a cleaned copy without modifying raw evidence.
                cleaned_record = record.model_copy(deep=True)
                cleaned_record.raw_text = clean_text(record.raw_text)

                quality = assess_text_quality(cleaned_record.raw_text)
                cleaned_record.extraction_quality = quality["quality"]

                cleaned_records.append({
                    **cleaned_record.model_dump(),
                    "quality_details": quality
                })

            # Include format in filenames because matching PDF and TXT
            # sources can have the same document ID.
            file_suffix = document.file_format.replace(".", "")

            raw_output = EXTRACTED_DIR / f"{document.document_id}_{file_suffix}.jsonl"
            cleaned_output = CLEANED_DIR / f"{document.document_id}_{file_suffix}.jsonl"

            save_records([record.model_dump() for record in extracted_records], raw_output)
            save_records(cleaned_records, cleaned_output)

            logger.info("Ingestion successful: %s", document.filename)

        except Exception:
            logger.exception("Ingestion failed: %s", file_info["filename"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_ingestion()