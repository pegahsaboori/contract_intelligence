from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"


def check_file_quality():

    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_DIR}"
        )

    files = [
        file
        for file in DATASET_DIR.rglob("*")
        if file.is_file()
    ]

    empty_files = []

    for file in files:

        if file.stat().st_size == 0:
            empty_files.append(file)

    print("Dataset Quality Report")
    print("-" * 40)

    print("Total files:", len(files))
    print("Empty files:", len(empty_files))

    for file in empty_files:
        print(file.relative_to(DATASET_DIR))

    if not files:
        print("\nWARNING: No files found.")

    elif not empty_files:
        print("\nNo empty files detected.")

    else:
        print("\nWARNING: Empty files detected.")


if __name__ == "__main__":
    check_file_quality()