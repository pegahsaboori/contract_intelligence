import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

JSON_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "CUAD_v1"
    / "CUAD_v1.json"
)


def explore_annotations():

    with JSON_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    print("Root keys:", list(dataset.keys()))

    contracts = dataset["data"]

    print("Total contracts:", len(contracts))

    first_contract = contracts[0]

    print("\nContract title:")
    print(first_contract["title"])

    first_paragraph = first_contract["paragraphs"][0]

    print("\nContext preview:")
    print(first_paragraph["context"][:500])

    first_question = first_paragraph["qas"][0]

    print("\nQuestion:")
    print(first_question["question"])

    print("\nAnswers:")
    print(first_question["answers"])


if __name__ == "__main__":
    explore_annotations()