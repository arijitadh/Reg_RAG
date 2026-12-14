
# hashing.py

import hashlib
from pathlib import Path


# Generate a SHA-256 fingerprint using the original file bytes.
def calculate_sha256(file_path: Path) -> str:

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(65536), b""):
            sha256.update(block)

    return sha256.hexdigest()