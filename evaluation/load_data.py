"""Load every evaluation example from the single editable dataset CSV."""

import csv
from pathlib import Path


DATASET = Path(__file__).parent / "dataset.csv"


def load_records():
    with DATASET.open(encoding="utf-8-sig", newline="") as file:
        records = []
        for line_number, row in enumerate(csv.DictReader(file), start=2):
            if not any(value and value.strip() for value in row.values() if value is not None):
                continue
            try:
                row["label"] = int(row["label"].strip())
            except (KeyError, AttributeError, ValueError) as error:
                raise ValueError(f"Invalid label in {DATASET.name}, row {line_number}") from error
            records.append(row)
    return records
