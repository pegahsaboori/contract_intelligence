from pathlib import Path
from collections import Counter
import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"


def validate_pdf(file_path):

    try:
        with pymupdf.open(file_path) as doc:

            if not doc.is_pdf:
                return "invalid_format"

            if doc.needs_pass:
                return "password_required"

            if doc.page_count == 0:
                return "no_pages"

            for page_number in range(doc.page_count):
                doc.load_page(page_number)

            if doc.is_repaired:
                return "repaired"

            return "valid"

    except pymupdf.FileDataError:
        return "corrupted"

    except Exception as error:
        return f"error: {error}"


def main():

    if not DATASET_DIR.exists():
        raise FileNotFoundError(DATASET_DIR)

    pdf_files = [
        file for file in DATASET_DIR.rglob("*")
        if file.is_file()
        and file.suffix.lower() == ".pdf"
    ]

    results = Counter()

    for file in pdf_files:

        status = validate_pdf(file)
        results[status] += 1

        if status != "valid":
            print(file.name, ":", status)

    print("\nPDF Structure Report")
    print("-" * 40)
    print("Total PDFs:", len(pdf_files))

    for status, count in results.items():
        print(f"{status}: {count}")


if __name__ == "__main__":
    main()