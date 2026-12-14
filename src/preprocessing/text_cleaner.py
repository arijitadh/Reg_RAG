
# text_cleaner.py

import re
import unicodedata


# Normalise extracted text without changing its regulatory meaning.
def clean_text(text: str) -> str:

    # Standardise Unicode characters.
    text = unicodedata.normalize("NFC", text)

    # Standardise line endings and remove null characters.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\x00", "")

    # Remove unnecessary horizontal whitespace.
    text = re.sub(r"[ \t]+", " ", text)

    # Reduce excessive blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()