from pathlib import Path
import json
import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"
REPORT_PATH = PROJECT_ROOT / "reports" / "document_analysis.json"


def analyze_document(file_path):

    pages = []

    with pymupdf.open(file_path) as doc:

        if doc.needs_pass:
            raise ValueError("Password required")

        for page in doc:

            text = page.get_text().strip()

            pages.append({
                "page_number": page.number + 1,
                "width": page.rect.width,
                "height": page.rect.height,
                "rotation": page.rotation,
                "character_count": len(text),
                "word_count": len(text.split()),
                "image_count": len(page.get_images()),
                "has_text": bool(text)
            })

        return {
            "file_name": file_path.name,
            "relative_path": file_path.relative_to(
                DATASET_DIR
            ).as_posix(),
            "page_count": doc.page_count,
            "metadata": doc.metadata,
            "pages": pages
        }


def main():

    if not DATASET_DIR.exists():
        raise FileNotFoundError(DATASET_DIR)

    pdf_files = sorted(
        file for file in DATASET_DIR.rglob("*")
        if file.is_file()
        and file.suffix.lower() == ".pdf"
    )

    documents = []
    failed = []

    for index, file in enumerate(pdf_files, 1):

        print(f"[{index}/{len(pdf_files)}] {file.name}")

        try:
            documents.append(analyze_document(file))

        except Exception as error:
            failed.append({
                "file": file.relative_to(DATASET_DIR).as_posix(),
                "error": str(error)
            })

    report = {
        "total_documents": len(pdf_files),
        "successful_documents": len(documents),
        "failed_documents": len(failed),
        "total_pages": sum(
            doc["page_count"] for doc in documents
        ),
        "documents": documents,
        "errors": failed
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\nDocument Analysis Report")
    print("-" * 40)
    print("Total documents:", len(pdf_files))
    print("Successful:", len(documents))
    print("Failed:", len(failed))
    print("Total pages:", report["total_pages"])
    print("Report saved:", REPORT_PATH)


if __name__ == "__main__":
    main()