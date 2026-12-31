from pathlib import Path
from collections import Counter
import hashlib
import json
import pymupdf


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"

ROUTING_PATH = PROJECT_ROOT / "reports" / "routing_report.json"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "native"

REPORT_PATH = PROJECT_ROOT / "reports" / "extraction_report.json"


def generate_document_id(relative_path):

    return hashlib.sha256(
        relative_path.encode("utf-8")
    ).hexdigest()


def extract_page(page):

    blocks = []

    for block in page.get_text("blocks", sort=True):

        if block[6] != 0:
            continue

        blocks.append({
            "block_id": block[5],
            "bbox": list(block[:4]),
            "text": block[4].strip()
        })

    text = page.get_text("text", sort=True).strip()

    return {
        "page_number": page.number + 1,
        "width": page.rect.width,
        "height": page.rect.height,
        "text": text,
        "character_count": len(text),
        "word_count": len(text.split()),
        "blocks": blocks
    }


def extract_document(document):

    relative_path = document["relative_path"]

    file_path = DATASET_DIR / relative_path

    document_id = generate_document_id(relative_path)

    pages = []

    with pymupdf.open(file_path) as pdf:

        for page_info in document["pages"]:

            page_number = page_info["page_number"]

            route = page_info["processing_route"]

            if route != "NATIVE_TEXT":

                pages.append({
                    "page_number": page_number,
                    "processing_route": route,
                    "status": "pending"
                })

                continue

            page = pdf.load_page(page_number - 1)

            result = extract_page(page)

            result["processing_route"] = route

            result["status"] = (
                "extracted" if result["text"]
                else "empty_extraction"
            )

            pages.append(result)

    return {
        "document_id": document_id,
        "file_name": document["file_name"],
        "relative_path": relative_path,
        "page_count": document["page_count"],
        "pages": pages
    }


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with ROUTING_PATH.open("r", encoding="utf-8") as file:
        routing = json.load(file)

    stats = Counter()

    errors = []

    for document in routing["documents"]:

        try:

            result = extract_document(document)

            output_path = OUTPUT_DIR / (
                result["document_id"] + ".json"
            )

            with output_path.open("w", encoding="utf-8") as file:

                json.dump(
                    result,
                    file,
                    indent=2,
                    ensure_ascii=False
                )

            stats["successful_documents"] += 1

            for page in result["pages"]:

                stats[page["status"]] += 1

                stats["total_characters"] += page.get(
                    "character_count", 0
                )

                stats["total_words"] += page.get(
                    "word_count", 0
                )

        except Exception as error:

            stats["failed_documents"] += 1

            errors.append({
                "file": document["relative_path"],
                "error": str(error)
            })

    report = {
        "total_documents": len(routing["documents"]),
        "statistics": dict(stats),
        "errors": errors
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with REPORT_PATH.open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("Native Text Extraction Report")
    print("-" * 40)

    print("Total documents:", report["total_documents"])

    for key in [
        "successful_documents",
        "failed_documents",
        "extracted",
        "pending",
        "empty_extraction",
        "total_characters",
        "total_words"
    ]:

        print(f"{key}: {stats[key]}")

    print("\nOutput directory:", OUTPUT_DIR)
    print("Report saved:", REPORT_PATH)


if __name__ == "__main__":
    main()