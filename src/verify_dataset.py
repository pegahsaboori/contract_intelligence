from pathlib import Path
from collections import Counter
from huggingface_hub import HfApi

from download_dataset import DATASET_ID, REVISION


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data" / "raw"


def verify_dataset():

    api = HfApi()

    remote_files = api.list_repo_files(
        repo_id=DATASET_ID,
        repo_type="dataset",
        revision=REVISION
    )

    remote_files = {
        file
        for file in remote_files
        if file.startswith("CUAD_v1/")
    }

    local_files = {
        file.relative_to(DATA_DIR).as_posix()
        for file in (DATA_DIR / "CUAD_v1").rglob("*")
        if file.is_file()
    }

    remote_extensions = Counter(
        Path(file).suffix.lower()
        for file in remote_files
    )

    local_extensions = Counter(
        Path(file).suffix.lower()
        for file in local_files
    )

    missing_files = remote_files - local_files
    extra_files = local_files - remote_files

    print("Remote Dataset:")
    print(remote_extensions)

    print("\nLocal Dataset:")
    print(local_extensions)

    print("\nMissing files:", len(missing_files))

    for file in sorted(missing_files):

        full_path = DATA_DIR / file

        path_length = len(str(full_path))

        print("\nMissing file:")
        print(file)

        print("Full path:")
        print(full_path)

        print("Filename length:", len(full_path.name))

        print("Path length:", path_length)

        if path_length >= 260:
            print("WARNING: Possible Windows MAX_PATH issue")

    print("\nExtra local files:", len(extra_files))

    for file in sorted(extra_files):
        print(file)

    if not missing_files:
        print("\nAll expected remote files are present.")
    else:
        print("\nDataset download is incomplete.")


if __name__ == "__main__":
    verify_dataset()