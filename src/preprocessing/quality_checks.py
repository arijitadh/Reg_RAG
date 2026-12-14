
# quality_checks.py


# Assess the quality of extracted text before downstream processing.
def assess_text_quality(text: str) -> dict:

    character_count = len(text.strip())
    issues = []

    if character_count == 0:
        issues.append("EMPTY_TEXT")

    elif character_count < 50:
        issues.append("VERY_SHORT_TEXT")

    if "\ufffd" in text:
        issues.append("REPLACEMENT_CHARACTERS")

    # Return a structured quality assessment.
    quality = "GOOD" if not issues else "REVIEW_REQUIRED"

    return {
        "quality": quality,
        "character_count": character_count,
        "issues": issues
    }