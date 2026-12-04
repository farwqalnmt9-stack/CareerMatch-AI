"""Summarize dataset quality risks before interpreting an accuracy number."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from load_data import load_records


records = load_records()
folder = Path(__file__).parent
dev = [row for row in records if row["split"] == "dev"]
test = [row for row in records if row["split"] == "test"]
catalog = [row for row in dev if "_catalog_" in row["pair_id"]]
jobs = defaultdict(list)
for row in records:
    jobs[row["job_id"]].append(row)

print("Total pairs:", len(records))
print("Development pairs:", len(dev), "Test pairs:", len(test))
print("Development jobs:", len({row["job_id"] for row in dev}))
print("Test jobs:", len({row["job_id"] for row in test}))
print("Catalog pairs:", len(catalog), f"({len(catalog) / len(records):.1%} of all pairs)")
print("Catalog unique rationales:", len({row["rationale"] for row in catalog}))
print("Catalog jobs with exactly 0/1/2:", sum(
    len(rows) == 3 and {row["label"] for row in rows} == {0, 1, 2}
    for job_id, rows in jobs.items() if "_catalog_" in job_id
))
print("Test labels:", dict(sorted(Counter(row["label"] for row in test).items())))
if len(test) < 100:
    print("WARNING: the held-out test is small; one error changes accuracy substantially.")
if catalog and len({row["rationale"] for row in catalog}) < len(catalog) / 20:
    print("WARNING: catalog rationales repeat heavily; review template effects before claiming general accuracy.")
metadata_path = folder / "trained_matcher_metrics.json"
if metadata_path.is_file():
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    current_hash = hashlib.sha256((folder / "dataset.csv").read_bytes()).hexdigest()
    if metadata.get("dataset_sha256") != current_hash:
        print("WARNING: dataset changed since model training; run train_model.py --save again.")
