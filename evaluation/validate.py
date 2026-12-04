"""Validate the manually authored pilot evaluation set."""

from collections import Counter, defaultdict

from load_data import load_records


records = load_records()
required = {"pair_id", "job_id", "split", "language", "job_title", "job_description", "resume_text", "label", "rationale"}

assert len(records) >= 80, len(records)
assert len({record["pair_id"] for record in records}) == len(records)
assert all(set(record) == required for record in records)
assert all(record["label"] in {0, 1, 2} for record in records)
assert all(record["split"] in {"dev", "test"} for record in records)
assert all(record["language"] in {"ar", "en"} for record in records)
assert all(len(record["resume_text"]) >= 80 and len(record["job_description"]) >= 80 for record in records)
assert all(record["pair_id"].strip() and record["job_id"].strip() and record["rationale"].strip() for record in records)

jobs = defaultdict(set)
for record in records:
    jobs[record["job_id"]].add(record["split"])
assert all(len(splits) == 1 for splits in jobs.values()), "A job leaks across splits"

print("Pairs", len(records))
print("Jobs", len(jobs))
print("Splits", dict(Counter(record["split"] for record in records)))
print("Languages", dict(Counter(record["language"] for record in records)))
print("Labels", dict(sorted(Counter(record["label"] for record in records).items())))
