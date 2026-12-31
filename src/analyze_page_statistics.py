from pathlib import Path
import json
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_PATH = (
    PROJECT_ROOT / "reports" / "document_analysis.json"
)


def main():

    with REPORT_PATH.open("r", encoding="utf-8") as file:
        report = json.load(file)

    stats = Counter()

    for document in report["documents"]:

        for page in document["pages"]:

            stats["total_pages"] += 1

            has_text = page["has_text"]
            has_image = page["image_count"] > 0

            if has_text and not has_image:
                stats["text_only"] += 1

            elif not has_text and has_image:
                stats["image_only"] += 1

            elif has_text and has_image:
                stats["text_and_image"] += 1

            else:
                stats["no_text_no_image"] += 1

            if 0 < page["character_count"] < 100:
                stats["low_text_pages"] += 1

            if page["rotation"] != 0:
                stats["rotated_pages"] += 1

    print("Page Statistics Report")
    print("-" * 40)

    print("Total documents:", report["total_documents"])
    print("Successful:", report["successful_documents"])
    print("Failed:", report["failed_documents"])

    for key in [
        "total_pages",
        "text_only",
        "image_only",
        "text_and_image",
        "no_text_no_image",
        "low_text_pages",
        "rotated_pages"
    ]:
        print(f"{key}: {stats[key]}")


if __name__ == "__main__":
    main()