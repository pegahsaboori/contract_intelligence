from pathlib import Path
from collections import Counter
import hashlib
import json
import shutil

import pymupdf
import pytesseract

from PIL import Image
from pytesseract import Output


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"

ROUTING_PATH = PROJECT_ROOT / "reports" / "routing_report.json"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "ocr"

REPORT_PATH = PROJECT_ROOT / "reports" / "ocr_report.json"

DPI = 300

LANGUAGE = "eng"


def configure_tesseract():

    executable = shutil.which("tesseract")

    if not executable:

        executable = Path(
            r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )

        if not executable.exists():
            raise FileNotFoundError("Tesseract not installed")

    pytesseract.pytesseract.tesseract_cmd = str(executable)

    print("Tesseract version:", pytesseract.get_tesseract_version())


def extract_ocr_page(page):

    pixmap = page.get_pixmap(
        dpi=DPI,
        colorspace=pymupdf.csRGB,
        alpha=False
    )

    image = Image.frombytes(
        "RGB",
        (pixmap.width, pixmap.height),
        pixmap.samples
    )

    data = pytesseract.image_to_data(
        image,
        lang=LANGUAGE,
        output_type=Output.DICT,
        config="--psm 3"
    )

    words = []

    lines = {}

    scale = 72 / DPI

    for i, value in enumerate(data["text"]):

        text = value.strip()

        confidence = float(data["conf"][i])

        if not text or confidence < 0:
            continue

        x = data["left"][i]
        y = data["top"][i]
        w = data["width"][i]
        h = data["height"][i]

        words.append({
            "text": text,
            "confidence": confidence,
            "bbox": [
                round(x * scale, 2),
                round(y * scale, 2),
                round((x + w) * scale, 2),
                round((y + h) * scale, 2)
            ]
        })

        line_id = (
            data["block_num"][i],
            data["par_num"][i],
            data["line_num"][i]
        )

        lines.setdefault(line_id, []).append(text)

    text = "\n".join(
        " ".join(line)
        for line in lines.values()
    )

    average_confidence = (
        sum(word["confidence"] for word in words)
        / len(words)
        if words else None
    )

    return {
        "page_number": page.number + 1,
        "processing_route": "OCR",
        "status": "extracted" if words else "empty_extraction",
        "engine": "tesseract",
        "dpi": DPI,
        "width": page.rect.width,
        "height": page.rect.height,
        "text": text,
        "character_count": len(text),
        "word_count": len(words),
        "average_confidence": (
            round(average_confidence, 2)
            if average_confidence is not None
            else None
        ),
        "words": words
    }


def main():

    configure_tesseract()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with ROUTING_PATH.open("r", encoding="utf-8") as file:
        routing = json.load(file)

    stats = Counter()
    errors = []

    for document in routing["documents"]:

        ocr_pages = [
            page for page in document["pages"]
            if page["processing_route"] == "OCR"
        ]

        if not ocr_pages:
            continue

        relative_path = document["relative_path"]

        document_id = hashlib.sha256(
            relative_path.encode("utf-8")
        ).hexdigest()

        results = []

        stats["target_pages"] += len(ocr_pages)

        try:

            with pymupdf.open(DATASET_DIR / relative_path) as pdf:

                for page_info in ocr_pages:

                    page_number = page_info["page_number"]

                    try:

                        page = pdf.load_page(page_number - 1)

                        result = extract_ocr_page(page)

                        results.append(result)

                    except Exception as error:

                        results.append({
                            "page_number": page_number,
                            "processing_route": "OCR",
                            "status": "failed",
                            "error": str(error)
                        })

            output_path = OUTPUT_DIR / f"{document_id}.json"

            with output_path.open("w", encoding="utf-8") as file:

                json.dump({
                    "document_id": document_id,
                    "file_name": document["file_name"],
                    "relative_path": relative_path,
                    "pages": results
                }, file, indent=2, ensure_ascii=False)

            stats["processed_documents"] += 1

            for result in results:

                stats[result["status"]] += 1

                stats["total_words"] += result.get(
                    "word_count", 0
                )

                stats["total_characters"] += result.get(
                    "character_count", 0
                )

                if result["status"] == "failed":

                    errors.append({
                        "file": relative_path,
                        "page": result["page_number"],
                        "error": result["error"]
                    })

        except Exception as error:

            stats["failed"] += len(ocr_pages)

            errors.append({
                "file": relative_path,
                "error": str(error)
            })

    report = {
        "statistics": dict(stats),
        "errors": errors
    }

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\nOCR Extraction Report")
    print("-" * 40)

    for key in [
        "processed_documents",
        "target_pages",
        "extracted",
        "empty_extraction",
        "failed",
        "total_words",
        "total_characters"
    ]:
        print(f"{key}: {stats[key]}")

    print("\nReport saved:", REPORT_PATH)


if __name__ == "__main__":
    main()