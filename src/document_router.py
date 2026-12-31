from pathlib import Path
from collections import Counter
import json

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    PROJECT_ROOT / "reports" / "document_analysis.json"
)

OUTPUT_PATH = (
    PROJECT_ROOT / "reports" / "routing_report.json"
)

MIN_TEXT_LENGTH = 100


def route_page(page):

    has_text = page["has_text"]
    has_image = page["image_count"] > 0
    character_count = page["character_count"]

    if not has_text and has_image:
        return "OCR"

    if not has_text and not has_image:
        return "REVIEW"

    if has_text and has_image:
        return "HYBRID"

    if character_count < MIN_TEXT_LENGTH:
        return "REVIEW"

    return "NATIVE_TEXT"


def main():

    with INPUT_PATH.open("r", encoding="utf-8") as file:
        analysis = json.load(file)

    routing_stats = Counter()
    documents = []

    for document in analysis["documents"]:

        pages = []

        for page in document["pages"]:

            route = route_page(page)

            routing_stats[route] += 1

            pages.append({
                "page_number": page["page_number"],
                "character_count": page["character_count"],
                "image_count": page["image_count"],
                "processing_route": route
            })

        documents.append({
            "file_name": document["file_name"],
            "relative_path": document["relative_path"],
            "page_count": document["page_count"],
            "pages": pages
        })

    report = {
        "total_documents": len(documents),
        "failed_analysis_documents": analysis["failed_documents"],
        "total_pages": sum(routing_stats.values()),
        "routing_statistics": dict(routing_stats),
        "documents": documents
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Document Routing Report")
    print("-" * 40)

    print("Total documents:", len(documents))
    print("Total pages:", report["total_pages"])

    for route in [
        "NATIVE_TEXT",
        "OCR",
        "HYBRID",
        "REVIEW"
    ]:
        print(f"{route}: {routing_stats[route]}")

    print("\nReport saved:", OUTPUT_PATH)


if __name__ == "__main__":
    main()