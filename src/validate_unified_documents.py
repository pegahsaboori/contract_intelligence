from pathlib import Path
from collections import Counter
import json

from pydantic import ValidationError

from schemas import DocumentSchema
from extract_text import generate_document_id


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = (
    PROJECT_ROOT / "data" / "processed" / "unified"
)

ROUTING_PATH = (
    PROJECT_ROOT / "reports" / "routing_report.json"
)

REPORT_PATH = (
    PROJECT_ROOT / "reports" / "validation_report.json"
)


def main():

    if not INPUT_DIR.exists():
        raise FileNotFoundError(INPUT_DIR)

    with ROUTING_PATH.open("r", encoding="utf-8") as file:
        routing = json.load(file)

    expected = {
        generate_document_id(doc["relative_path"]): doc
        for doc in routing["documents"]
    }

    files = sorted(INPUT_DIR.glob("*.json"))

    actual_ids = {file.stem for file in files}

    missing_ids = set(expected) - actual_ids
    extra_ids = actual_ids - set(expected)

    stats = Counter()
    errors = []

    for file in files:

        try:

            document = DocumentSchema.model_validate_json(
                file.read_text(encoding="utf-8"),
                strict=True
            )

            if file.stem != document.document_id:
                raise ValueError("Filename ID mismatch")

            expected_id = generate_document_id(
                document.relative_path
            )

            if expected_id != document.document_id:
                raise ValueError("Document ID mismatch")

            source = expected.get(document.document_id)

            if source is None:
                raise ValueError("Unexpected document")

            if document.page_count != source["page_count"]:
                raise ValueError("Source page count mismatch")

            if document.relative_path != source["relative_path"]:
                raise ValueError("Source path mismatch")

            for page, source_page in zip(
                document.pages, source["pages"]
            ):

                if page.original_route != source_page["processing_route"]:
                    raise ValueError("Page route mismatch")

            stats["valid_documents"] += 1

            stats["total_pages"] += document.page_count

            stats["pages_with_text"] += (
                document.pages_with_text
            )

            for page in document.pages:
                stats[page.status] += 1

        except (ValidationError, ValueError, OSError) as error:

            stats["invalid_documents"] += 1

            errors.append({
                "file": file.name,
                "error": str(error)
            })

    dataset_valid = (
        bool(expected)
        and not missing_ids
        and not extra_ids
        and stats["invalid_documents"] == 0
        and stats["valid_documents"] == len(expected)
        and stats["total_pages"] == routing["total_pages"]
        and stats["missing"] == 0
        and stats["pending"] == 0
        and stats["failed"] == 0
    )

    report = {
        "expected_documents": len(expected),
        "total_files": len(files),
        "dataset_valid": dataset_valid,
        "statistics": dict(stats),
        "missing_document_ids": sorted(missing_ids),
        "extra_document_ids": sorted(extra_ids),
        "errors": errors
    }

    REPORT_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    with REPORT_PATH.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("Final Validation Report")
    print("-" * 40)

    print("Expected documents:", len(expected))
    print("Total files:", len(files))
    print("Missing documents:", len(missing_ids))
    print("Extra documents:", len(extra_ids))

    for key in [
        "valid_documents",
        "invalid_documents",
        "total_pages",
        "pages_with_text",
        "extracted",
        "blank_candidate",
        "needs_review",
        "missing",
        "pending",
        "failed"
    ]:
        print(f"{key}: {stats[key]}")

    print("Dataset valid:", dataset_valid)
    print("Report saved:", REPORT_PATH)

    if not dataset_valid:
        raise SystemExit(1)


if __name__ == "__main__":
    main()