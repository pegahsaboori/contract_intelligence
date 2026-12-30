from pathlib import Path
from collections import defaultdict
import hashlib


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"

CHUNK_SIZE = 1024 * 1024


def calculate_file_hash(file_path):

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:

        while chunk := file.read(CHUNK_SIZE):

            sha256.update(chunk)

    return sha256.hexdigest()


def detect_duplicates():

    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_DIR}"
        )

    files = sorted(
        file
        for file in DATASET_DIR.rglob("*")
        if file.is_file()
    )

    hash_groups = defaultdict(list)

    failed_files = []

    for file in files:

        try:

            file_hash = calculate_file_hash(file)

            hash_groups[file_hash].append(file)

        except OSError as error:

            failed_files.append((file, str(error)))

    duplicates = {
        file_hash: paths
        for file_hash, paths in hash_groups.items()
        if len(paths) > 1
    }

    duplicate_count = sum(
        len(paths) - 1
        for paths in duplicates.values()
    )

    print("Duplicate Detection Report")
    print("-" * 40)

    print("Total files:", len(files))
    print("Successfully hashed:", len(files) - len(failed_files))
    print("Unique hashes:", len(hash_groups))
    print("Duplicate groups:", len(duplicates))
    print("Redundant copies:", duplicate_count)
    print("Failed files:", len(failed_files))

    for file_hash, paths in duplicates.items():

        print("\nSHA-256:", file_hash)

        for path in paths:

            print(" -", path.relative_to(DATASET_DIR))

    for file, error in failed_files:

        print("\nFailed file:", file)
        print("Error:", error)

    if not files:
        print("\nWARNING: No files found.")

    elif failed_files:
        print("\nWARNING: Duplicate scan is incomplete.")

    elif not duplicates:
        print("\nNo exact duplicate files detected.")

    else:
        print("\nDuplicate files detected.")


if __name__ == "__main__":
    detect_duplicates()