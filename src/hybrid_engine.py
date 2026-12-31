from pathlib import Path
from collections import Counter
import json
import io

import pymupdf
import pytesseract

from PIL import Image

from extract_text import extract_page, generate_document_id
from ocr_engine import configure_tesseract


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"

ROUTING_PATH = PROJECT_ROOT / "reports" / "routing_report.json"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "hybrid"

REPORT_PATH = PROJECT_ROOT / "reports" / "hybrid_report.json"

MIN_IMAGE_AREA_RATIO = 0.05


def process_hybrid_page(page):

    native = extract_page(page)

    image_results = []

    page_area = page.rect.get_area()

    for block in page.get_text("dict")["blocks"]:

        if block["type"] != 1:
            continue

        rect = pymupdf.Rect(block["bbox"]) & page.rect

        if rect.is_empty or page_area <= 0:
            continue

        area_ratio = rect.get_area() / page_area

        if area_ratio < MIN_IMAGE_AREA_RATIO:
            continue

        result = {
            "bbox": list(rect),
            "area_ratio": round(area_ratio, 4)
        }

        try:

            with Image.open(io.BytesIO(block["image"])) as image:

                text = pytesseract.image_to_string(
                    image.convert("RGB"),
                    lang="eng",
                    config="--psm 3",
                    timeout=60
                ).strip()

            result["text"] = text

            result["status"] = (
                "extracted" if text else "empty_extraction"
            )

        except Exception as error:

            result["status"] = "failed"
            result["error"] = str(error)

        image_results.append(result)

    failed_images = any(
        image["status"] == "failed"
        for image in image_results
    )

    has_content = bool(native["text"]) or any(
        image.get("text") for image in image_results
    )

    if failed_images:
        status = "needs_review"

    elif has_content:
        status = "extracted"

    else:
        status = "empty_extraction"

    return {
        "page_number": page.number + 1,
        "processing_route": "HYBRID",
        "status": status,
        "width": native["width"],
        "height": native["height"],
        "native_text": native["text"],
        "native_blocks": native["blocks"],
        "native_word_count": native["word_count"],
        "image_regions": image_results
    }


def main():

    configure_tesseract()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with ROUTING_PATH.open("r", encoding="utf-8") as file:
        routing = json.load(file)

    stats = Counter()

    errors = []

    for document in routing["documents"]:

        target_pages = [
            page for page in document["pages"]
            if page["processing_route"] == "HYBRID"
        ]

        if not target_pages:
            continue

        relative_path = document["relative_path"]

        document_id = generate_document_id(relative_path)

        stats["target_pages"] += len(target_pages)

        pages = []

        try:

            with pymupdf.open(DATASET_DIR / relative_path) as pdf:

                for page_info in target_pages:

                    page_number = page_info["page_number"]

                    try:

                        page = pdf.load_page(page_number - 1)

                        result = process_hybrid_page(page)

                    except Exception as error:

                        result = {
                            "page_number": page_number,
                            "processing_route": "HYBRID",
                            "status": "failed",
                            "error": str(error)
                        }

                    pages.append(result)

            output_path = OUTPUT_DIR / f"{document_id}.json"

            with output_path.open("w", encoding="utf-8") as file:

                json.dump({
                    "document_id": document_id,
                    "file_name": document["file_name"],
                    "relative_path": relative_path,
                    "pages": pages
                }, file, indent=2, ensure_ascii=False)

            stats["processed_documents"] += 1

            for page in pages:

                stats[page["status"]] += 1

                stats["native_words"] += page.get(
                    "native_word_count", 0
                )

                if page["status"] == "failed":
                    errors.append({
                        "file": relative_path,
                        "page": page["page_number"],
                        "error": page["error"]
                    })

                for image in page.get("image_regions", []):

                    stats["ocr_images"] += 1

                    stats["ocr_words"] += len(
                        image.get("text", "").split()
                    )

                    stats[
                        "image_" + image["status"]
                    ] += 1

                    if image["status"] == "failed":
                        errors.append({
                            "file": relative_path,
                            "page": page["page_number"],
                            "bbox": image["bbox"],
                            "error": image["error"]
                        })

        except Exception as error:

            stats["failed"] += len(target_pages)

            errors.append({
                "file": relative_path,
                "error": str(error)
            })

    report = {
        "statistics": dict(stats),
        "errors": errors
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\nHybrid Extraction Report")
    print("-" * 40)

    for key in [
        "processed_documents",
        "target_pages",
        "extracted",
        "needs_review",
        "empty_extraction",
        "failed",
        "native_words",
        "ocr_images",
        "ocr_words",
        "image_extracted",
        "image_empty_extraction",
        "image_failed"
    ]:
        print(f"{key}: {stats[key]}")

    print("\nReport saved:", REPORT_PATH)


if __name__ == "__main__":
    main()