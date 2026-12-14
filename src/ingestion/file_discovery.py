
# file_discovery.py

from pathlib import Path
import logging

from config.paths import RAW_DIR
from config.constants import SUPPORTED_EXTENSIONS
from src.utils.hashing import calculate_sha256

logger = logging.getLogger(__name__)


# Discover supported regulatory documents in the raw folder.
def discover_files() -> list[dict]:

    discovered_files = []

    for file_path in RAW_DIR.rglob("*"):

        # Ignore directories, hidden files and temporary Office files.
        if not file_path.is_file() or file_path.name.startswith(".") or file_path.name.startswith("~$"):
            continue

        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        file_hash = calculate_sha256(file_path)

        file_record = {
            "filename": file_path.name,
            "source_path": str(file_path.resolve()),
            "file_format": file_path.suffix.lower(),
            "sha256": file_hash
        }

        discovered_files.append(file_record)

        logger.info("Discovered document: %s", file_path.name)

    logger.info("Total discovered documents: %d", len(discovered_files))

    return discovered_files