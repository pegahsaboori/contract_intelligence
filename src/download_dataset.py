from pathlib import Path
from huggingface_hub import snapshot_download


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data" / "raw"

DATASET_ID = "theatticusproject/cuad"

REVISION = "a3c393f5d103fd0c516374e4fdff676c8176dcb1"


def download_dataset():

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    dataset_path = snapshot_download(
        repo_id=DATASET_ID,
        repo_type="dataset",
        revision=REVISION,
        local_dir=DATA_DIR,
        allow_patterns=["CUAD_v1/**"]
    )

    print("Dataset downloaded successfully.")
    print(f"Dataset path: {dataset_path}")


if __name__ == "__main__":
    download_dataset()