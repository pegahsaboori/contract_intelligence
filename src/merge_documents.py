from pathlib import Path
from collections import Counter
import json

from extract_text import generate_document_id


PROJECT_ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

ROUTING_PATH = PROJECT_ROOT / "reports" / "routing_report.json"

OUTPUT_DIR = PROCESSED_DIR / "unified"

REPORT_PATH = PROJECT_ROOT / "reports" / "merge_report.json"

SCHEMA_VERSION = "1.0"


def load_json(path):

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_engine_pages(engine, document_id):

    path = PROCESSED_DIR / engine / f"{document_id}.json"

    if not path.exists():
        return {}

    document = load_json(path)

    if document["document_id"] != document_id:
        raise ValueError("Document ID mismatch")

    pages = {}

    for page in document["pages"]:

        number = page["page_number"]

        if number in pages:
            raise ValueError(f"Duplicate page: {number}")

        pages[number] = page

    return pages


def normalize_page(page, engine, original_route):

    native_text = ""
    ocr_text = ""
    blocks = []
    words = []
    image_regions = []

    if engine == "native":

        native_text = page.get("text", "")
        blocks = page.get("blocks", [])

    elif engine == "ocr":

        ocr_text = page.get("text", "")
        words = page.get("words", [])

    elif engine == "hybrid":

        native_text = page.get("native_text", "")
        blocks = page.get("native_blocks", [])

        image_regions = page.get("image_regions", [])

        ocr_text = "\n".join(
            region.get("text", "")
            for region in image_regions
            if region.get("text")
        )

    elif engine == "review":

        native_text = page.get("native_text", "")
        ocr_text = page.get("ocr_text", "")
        blocks = page.get("native_blocks", [])

    # Preserve OCR separately to avoid blind duplication.
    primary_text = native_text or ocr_text

    status = page.get("status", "missing")

    if status == "extracted" and not primary_text:
        status = "empty_extraction"

    return {
        "page_number": page["page_number"],
        "original_route": original_route,
        "engine": engine,
        "status": status,
        "width": page.get("width"),
        "height": page.get("height"),
        "text": primary_text,
        "native_text": native_text,
        "ocr_text": ocr_text,
        "character_count": len(primary_text),
        "word_count": len(primary_text.split()),
        "blocks": blocks,
        "ocr_words": words,
        "image_regions": image_regions,
        "average_confidence": page.get(
            "average_confidence"
        ),
        "error": page.get("error")
    }


def merge_document(document):

    relative_path = document["relative_path"]

    document_id = generate_document_id(relative_path)

    engines = {
        engine: load_engine_pages(engine, document_id)
        for engine in [
            "native",
            "ocr",
            "hybrid",
            "review"
        ]
    }

    merged_pages = []

    route_map = {
        "NATIVE_TEXT": "native",
        "OCR": "ocr",
        "HYBRID": "hybrid",
        "REVIEW": "review"
    }

    for page_info in document["pages"]:

        number = page_info["page_number"]

        route = page_info["processing_route"]

        engine = route_map[route]

        # Review results override earlier OCR attempts.
        if number in engines["review"]:
            engine = "review"

        page = engines[engine].get(number)

        if page is None:

            page = {
                "page_number": number,
                "status": "missing"
            }

        result = normalize_page(page, engine, route)

        merged_pages.append(result)

    merged_pages.sort(
        key=lambda page: page["page_number"]
    )

    expected = list(
        range(1, document["page_count"] + 1)
    )

    actual = [
        page["page_number"]
        for page in merged_pages
    ]

    if actual != expected:
        raise ValueError("Page sequence mismatch")

    full_text = "\n\n".join(
        page["text"]
        for page in merged_pages
        if page["text"]
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "document_id": document_id,
        "file_name": document["file_name"],
        "relative_path": relative_path,
        "page_count": document["page_count"],
        "pages_with_text": sum(
            bool(page["text"])
            for page in merged_pages
        ),
        "full_text": full_text,
        "total_characters": len(full_text),
        "total_words": len(full_text.split()),
        "pages": merged_pages
    }


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    routing = load_json(ROUTING_PATH)

    stats = Counter()
    errors = []

    for document in routing["documents"]:

        try:

            result = merge_document(document)

            output_path = OUTPUT_DIR / (
                result["document_id"] + ".json"
            )

            with output_path.open(
                "w", encoding="utf-8"
            ) as file:

                json.dump(
                    result,
                    file,
                    indent=2,
                    ensure_ascii=False
                )

            stats["successful_documents"] += 1

            stats["total_pages"] += result["page_count"]

            stats["pages_with_text"] += result[
                "pages_with_text"
            ]

            stats["total_words"] += result["total_words"]

            for page in result["pages"]:

                stats[page["status"]] += 1

                stats["pages_without_text"] += (
                    not bool(page["text"])
                )

        except Exception as error:

            stats["failed_documents"] += 1

            errors.append({
                "file": document["relative_path"],
                "error": str(error)
            })

    report = {
        "schema_version": SCHEMA_VERSION,
        "total_documents": len(routing["documents"]),
        "expected_pages": routing["total_pages"],
        "statistics": dict(stats),
        "errors": errors
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with REPORT_PATH.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("Unified Document Report")
    print("-" * 40)

    print("Total documents:", report["total_documents"])

    for key in [
        "successful_documents",
        "failed_documents",
        "total_pages",
        "pages_with_text",
        "pages_without_text",
        "extracted",
        "blank_candidate",
        "needs_review",
        "empty_extraction",
        "pending",
        "missing",
        "failed",
        "total_words"
    ]:

        print(f"{key}: {stats[key]}")

    print(
        "Page count matches:",
        stats["total_pages"] == routing["total_pages"]
    )

    print("\nOutput directory:", OUTPUT_DIR)
    print("Report saved:", REPORT_PATH)


if __name__ == "__main__":
    main()