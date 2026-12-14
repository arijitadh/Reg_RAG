
# paths.py

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


# Source documents
DATA_DIR = PROJECT_ROOT / "data"

RAW_DIR = DATA_DIR / "raw"
EXTRACTED_DIR = DATA_DIR / "extracted"
CLEANED_DIR = DATA_DIR / "cleaned"
STRUCTURED_DIR = DATA_DIR / "structured"
CHUNK_DIR = DATA_DIR / "chunks"
EVALUATION_DIR = DATA_DIR / "evaluation"


# Storage
STORAGE_DIR = PROJECT_ROOT / "storage"

DENSE_DIR = STORAGE_DIR / "dense"
SPARSE_DIR = STORAGE_DIR / "sparse"
METADATA_DIR = STORAGE_DIR / "metadata"
OUTPUT_DIR = STORAGE_DIR / "outputs"


# Application infrastructure
CONFIG_DIR = PROJECT_ROOT / "config"
LOG_DIR = PROJECT_ROOT / "logs"
TRACE_DIR = PROJECT_ROOT / "traces"

DATABASE_PATH = METADATA_DIR / "regulatoryrag.db"


DIRECTORIES = [
    RAW_DIR,
    EXTRACTED_DIR,
    CLEANED_DIR,
    STRUCTURED_DIR,
    CHUNK_DIR,
    EVALUATION_DIR,
    DENSE_DIR,
    SPARSE_DIR,
    METADATA_DIR,
    OUTPUT_DIR,
    LOG_DIR,
    TRACE_DIR,
]


def create_directories():

    for directory in DIRECTORIES:
        directory.mkdir(parents=True, exist_ok=True)