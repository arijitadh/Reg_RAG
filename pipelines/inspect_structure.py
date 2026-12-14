
# inspect_structure.py

import json
from config.paths import STRUCTURED_DIR


def main():

    for document_id in [
        "CBUAE_EN_5974_VER1",
        "CBUAE_EN_5996_VER1"
    ]:

        marker_file = STRUCTURED_DIR / f"{document_id}_markers.jsonl"

        print(f"\n{'=' * 70}")
        print(f"DOCUMENT: {document_id}")
        print(f"{'=' * 70}")

        with marker_file.open("r", encoding="utf-8") as file:

            for line in file:

                marker = json.loads(line)

                if marker["marker_type"] == "ARTICLE":

                    print(
                        f"Article {marker['number']} | "
                        f"Page {marker['page_number']} | "
                        f"Line {marker['line_number']} | "
                        f"{marker['original_line']}"
                    )


if __name__ == "__main__":
    main()