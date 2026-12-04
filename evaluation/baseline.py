"""Score the current vocabulary matcher on the synthetic pilot set."""

import sys
from collections import Counter
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.skills import compare_skills  # noqa: E402
from load_data import load_records


def macro_f1(true_labels, predicted_labels):
    scores = []
    for label in (0, 1, 2):
        true_positive = sum(a == label and b == label for a, b in zip(true_labels, predicted_labels))
        false_positive = sum(a != label and b == label for a, b in zip(true_labels, predicted_labels))
        false_negative = sum(a == label and b != label for a, b in zip(true_labels, predicted_labels))
        denominator = 2 * true_positive + false_positive + false_negative
        scores.append(2 * true_positive / denominator if denominator else 0)
    return sum(scores) / len(scores)


def classify(score, lower, upper):
    if score < lower:
        return 0
    if score < upper:
        return 1
    return 2


def accuracy(true_labels, predicted_labels):
    return sum(actual == predicted for actual, predicted in zip(true_labels, predicted_labels)) / len(true_labels)


records = load_records()
for record in records:
    record["score"] = compare_skills(record["resume_text"], record["job_description"])[0]

development = [record for record in records if record["split"] == "dev"]
test = [record for record in records if record["split"] == "test"]

best = None
for lower in range(10, 91, 10):
    for upper in range(lower + 10, 101, 10):
        score = macro_f1(
            [record["label"] for record in development],
            [classify(record["score"], lower, upper) for record in development],
        )
        if best is None or score > best[0]:
            best = score, lower, upper

_, lower, upper = best
print(f"Thresholds chosen on dev: 0 < {lower}, 1 < {upper}, otherwise 2")
for name, group in (("dev", development), ("test", test)):
    true_labels = [record["label"] for record in group]
    predicted = [classify(record["score"], lower, upper) for record in group]
    print(
        f"{name}: n={len(group)}, "
        f"accuracy={accuracy(true_labels, predicted):.3f}, "
        f"macro-F1={macro_f1(true_labels, predicted):.3f}"
    )
    print("  actual", dict(sorted(Counter(true_labels).items())))
    print("  predicted", dict(sorted(Counter(predicted).items())))
