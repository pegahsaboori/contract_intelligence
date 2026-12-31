from pathlib import Path
from collections import Counter
import json

import pymupdf
import pytesseract

from PIL import Image, ImageChops

from extract_text import extract_page, generate_document_id
from ocr_engine import configure_tesseract


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"

ROUTING_PATH = PROJECT_ROOT / "reports" / "routing_report.json"

OCR_DIR = PROJECT_ROOT / "data" / "processed" / "ocr"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "review"

REPORT_PATH = PROJECT_ROOT / "reports" / "review_report.json"


def find_empty_ocr_pages():

    targets = set()

    for file in OCR_DIR.glob("*.json"):

        with file.open("r", encoding="utf-8") as f:
            document = json.load(f)

        for page in document["pages"]:

            if page["status"] in [
                "empty_extraction", "failed"
            ]:

                targets.add((
                    document["relative_path"],
                    page["page_number"]
                ))

    return targets


def render_page(page, dpi=300):

    pixmap = page.get_pixmap(
        dpi=dpi,
        colorspace=pymupdf.csRGB,
        alpha=False
    )

    return Image.frombytes(
        "RGB",
        (pixmap.width, pixmap.height),
        pixmap.samples
    )


def is_blank_candidate(image):

    gray = image.convert("L")

    white = Image.new("L", gray.size, 255)

    difference = ImageChops.difference(gray, white)

    return difference.getbbox() is None


def process_review_page(page, original_route):

    native = extract_page(page)

    image = render_page(page)

    result = {
        "page_number": page.number + 1,
        "processing_route": "REVIEW",
        "original_route": original_route,
        "width": native["width"],
        "height": native["height"],
        "native_text": native["text"],
        "native_blocks": native["blocks"],
        "ocr_text": "",
        "text": "",
        "selected_method": None
    }

    if is_blank_candidate(image) and not native["text"]:

        result["status"] = "blank_candidate"

        return result

    ocr_text = pytesseract.image_to_string(
        image,
        lang="eng",
        config="--psm 11",
        timeout=60
    ).strip()

    result["ocr_text"] = ocr_text

    if native["text"]:

        result["text"] = native["text"]
        result["selected_method"] = "native"

        result["status"] = (
            "needs_review"
            if ocr_text else "extracted"
        )

    elif ocr_text:

        result["text"] = ocr_text
        result["selected_method"] = "ocr"
        result["status"] = "extracted"

    else:

        result["status"] = "needs_review"

    return result


def main():

    configure_tesseract()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    empty_ocr_pages = find_empty_ocr_pages()

    with ROUTING_PATH.open("r", encoding="utf-8") as f:
        routing = json.load(f)

    stats = Counter()

    errors = []

    for document in routing["documents"]:

        relative_path = document["relative_path"]

        targets = [
            page for page in document["pages"]
            if page["processing_route"] == "REVIEW"
            or (
                relative_path,
                page["page_number"]
            ) in empty_ocr_pages
        ]

        if not targets:
            continue

        stats["target_pages"] += len(targets)

        document_id = generate_document_id(relative_path)

        results = []

        try:

            with pymupdf.open(
                DATASET_DIR / relative_path
            ) as pdf:

                for target in targets:

                    page_number = target["page_number"]

                    try:

                        page = pdf.load_page(page_number - 1)

                        result = process_review_page(
                            page,
                            target["processing_route"]
                        )

                    except Exception as error:

                        result = {
                            "page_number": page_number,
                            "status": "failed",
                            "error": str(error)
                        }

                        errors.append({
                            "file": relative_path,
                            "page": page_number,
                            "error": str(error)
                        })

                    results.append(result)

            output_path = OUTPUT_DIR / f"{document_id}.json"

            with output_path.open("w", encoding="utf-8") as f:

                json.dump({
                    "document_id": document_id,
                    "file_name": document["file_name"],
                    "relative_path": relative_path,
                    "pages": results
                }, f, indent=2, ensure_ascii=False)

            stats["processed_documents"] += 1

            for result in results:

                stats[result["status"]] += 1

                stats["pages_with_text"] += bool(
                    result.get("text")
                )

                stats["total_words"] += len(
                    result.get("text", "").split()
                )

                method = result.get("selected_method")

                if method:
                    stats[f"selected_{method}"] += 1

        except Exception as error:

            stats["failed"] += len(targets)

            errors.append({
                "file": relative_path,
                "error": str(error)
            })

    report = {
        "statistics": dict(stats),
        "errors": errors
    }

    REPORT_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    with REPORT_PATH.open("w", encoding="utf-8") as f:

        json.dump(report, f, indent=2, ensure_ascii=False)

    print("\nReview Processing Report")
    print("-" * 40)

    for key in [
        "processed_documents",
        "target_pages",
        "extracted",
        "blank_candidate",
        "needs_review",
        "failed",
        "pages_with_text",
        "selected_native",
        "selected_ocr",
        "total_words"
    ]:

        print(f"{key}: {stats[key]}")

    print("\nReport saved:", REPORT_PATH)


if __name__ == "__main__":
    main()