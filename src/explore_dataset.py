from pathlib import Path
from collections import Counter
import json


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"

REPORT_DIR = PROJECT_ROOT / "reports"


def explore_dataset():

    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_DIR}"
        )

    files = [
        file
        for file in DATASET_DIR.rglob("*")
        if file.is_file()
    ]

    extensions = Counter(
        file.suffix.lower()
        for file in files
    )

    total_size = sum(
        file.stat().st_size
        for file in files
    )

    empty_files = [
        file
        for file in files
        if file.stat().st_size == 0
    ]

    pdf_files = [
        file
        for file in files
        if file.suffix.lower() == ".pdf"
    ]

    txt_files = [
        file
        for file in files
        if file.suffix.lower() == ".txt"
    ]

    report = {
        "dataset": "CUAD",
        "version": "v1",
        "total_files": len(files),
        "file_extensions": dict(extensions),
        "pdf_count": len(pdf_files),
        "txt_count": len(txt_files),
        "total_size_bytes": total_size,
        "total_size_mib": round(
            total_size / 1024**2, 2
        ),
        "empty_file_count": len(empty_files),
        "empty_pdf_count": sum(
            file.stat().st_size == 0
            for file in pdf_files
        ),
        "empty_txt_count": sum(
            file.stat().st_size == 0
            for file in txt_files
        ),
        "empty_files": [
            file.relative_to(DATASET_DIR).as_posix()
            for file in empty_files
        ]
    }

    print("Dataset Overview")
    print("-" * 40)

    print(f"Total files: {len(files)}")

    for extension, count in extensions.most_common():
        print(f"{extension}: {count}")

    print(f"Total size: {total_size / 1024**2:.2f} MiB")

    print(f"Empty files: {len(empty_files)}")

    return report


def save_dataset_report(report):

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = REPORT_DIR / "dataset_overview.json"

    with report_path.open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nReport saved: {report_path}")

    return report_path


if __name__ == "__main__":

    report = explore_dataset()

    save_dataset_report(report)