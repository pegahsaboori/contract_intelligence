from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_DIR = PROJECT_ROOT / "data" / "raw" / "CUAD_v1"

PDF_SIGNATURE = b"%PDF-"

HEADER_SIZE = 1024


def validate_pdf_signature(file_path):

    with file_path.open("rb") as file:

        header = file.read(HEADER_SIZE)

    return PDF_SIGNATURE in header


def validate_file_signatures():

    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_DIR}"
        )

    pdf_files = sorted(
        file
        for file in DATASET_DIR.rglob("*")
        if file.is_file()
        and file.suffix.lower() == ".pdf"
    )

    valid_files = []

    invalid_files = []

    failed_files = []

    for file in pdf_files:

        try:

            if validate_pdf_signature(file):

                valid_files.append(file)

            else:

                invalid_files.append(file)

        except OSError as error:

            failed_files.append((file, str(error)))

    print("PDF Signature Validation Report")
    print("-" * 40)

    print("Total PDF files:", len(pdf_files))
    print("Valid signatures:", len(valid_files))
    print("Invalid signatures:", len(invalid_files))
    print("Failed files:", len(failed_files))

    for file in invalid_files:

        print("\nInvalid PDF signature:")
        print(file.relative_to(DATASET_DIR))

    for file, error in failed_files:

        print("\nFailed file:", file)
        print("Error:", error)

    if not pdf_files:

        print("\nWARNING: No PDF files found.")

    elif invalid_files or failed_files:

        print("\nWARNING: PDF signature issues detected.")

    else:

        print("\nAll PDF signatures passed.")


if __name__ == "__main__":
    validate_file_signatures()