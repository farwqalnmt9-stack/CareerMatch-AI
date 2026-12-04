"""Small local similarity experiment, with threshold selection on dev jobs only."""

import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.skills import compare_skills, normalize  # noqa: E402
from load_data import load_records


def grams(text):
    cleaned = re.sub(r"[^\w\s]", " ", normalize(text))
    return Counter(cleaned[index:index + 3] for index in range(len(cleaned) - 2) if " " not in cleaned[index:index + 3])


def cosine(left, right):
    common = sum(value * right.get(key, 0) for key, value in left.items())
    size = math.sqrt(sum(value * value for value in left.values()) * sum(value * value for value in right.values()))
    return common / size if size else 0.0


def features(record):
    resume = normalize(record["resume_text"])
    job = normalize(record["job_description"])
    title = normalize(record["job_title"])
    lexical = cosine(grams(resume), grams(job))
    domain = cosine(grams(resume), grams(title))
    skill_score = compare_skills(resume, job)[0] / 100
    negations = len(re.findall(r"\b(?:no|not|never|without|لم|لا|ليس|لكن)\b", resume))
    return lexical, domain, skill_score, min(negations, 2)


def score(vector, weights):
    return sum(value * weight for value, weight in zip(vector, weights))


def classify(value, low, high):
    return 0 if value < low else 1 if value < high else 2


def macro_f1(actual, predicted):
    values = []
    for label in (0, 1, 2):
        true_positive = sum(a == label and p == label for a, p in zip(actual, predicted))
        false_positive = sum(a != label and p == label for a, p in zip(actual, predicted))
        false_negative = sum(a == label and p != label for a, p in zip(actual, predicted))
        denominator = 2 * true_positive + false_positive + false_negative
        values.append(2 * true_positive / denominator if denominator else 0)
    return sum(values) / 3


records = load_records()
dev = [record for record in records if record["split"] == "dev"]
test = [record for record in records if record["split"] == "test"]
for record in records:
    record["features"] = features(record)

best = None
for weights in ((1, 1, 0, -.1), (1, 2, 0, -.1), (1, 2, .25, -.1),
                (2, 1, 0, -.1), (2, 1, .25, -.1), (1, 1, .5, -.15),
                (1, 1, 0, -.25), (2, 1, .25, -.25)):
    values = [score(record["features"], weights) for record in dev]
    for low in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4):
        for high in (0.4, 0.5, 0.6, 0.7, 0.8):
            if high <= low:
                continue
            predicted = [classify(value, low, high) for value in values]
            actual = [record["label"] for record in dev]
            metric = macro_f1(actual, predicted)
            if best is None or metric > best[0]:
                best = metric, weights, low, high

_, weights, low, high = best
print("Selected on dev", weights, low, high)
for name, group in (("dev", dev), ("test", test)):
    actual = [record["label"] for record in group]
    predicted = [classify(score(record["features"], weights), low, high) for record in group]
    accuracy = sum(a == p for a, p in zip(actual, predicted)) / len(group)
    print(name, "accuracy", round(accuracy, 3), "macro-F1", round(macro_f1(actual, predicted), 3))
    if name == "test":
        for record, guess in zip(group, predicted):
            if record["label"] != guess:
                print("error", record["pair_id"], "expected", record["label"], "predicted", guess)
