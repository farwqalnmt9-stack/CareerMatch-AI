"""Train on development jobs, select with grouped CV, evaluate once on held-out jobs."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import LinearSVC

from core.ml_features import combined_text, pair_features, resume_text
from load_data import load_records


def text_branch(selector, analyzer, ngram_range):
    return Pipeline([
        ("select", FunctionTransformer(selector, validate=False)),
        ("tfidf", TfidfVectorizer(
            analyzer=analyzer, ngram_range=ngram_range, min_df=2,
            sublinear_tf=True, max_features=60000,
        )),
    ])


def make_model(name):
    if "pair" not in name:
        raise ValueError("A resume/job matcher must include pair features")
    branches = [
        ("resume_words", text_branch(resume_text, "word", (1, 2))),
        ("resume_chars", text_branch(resume_text, "char", (3, 5))),
    ]
    branches.append(("pair", Pipeline([
        ("extract", FunctionTransformer(pair_features, validate=False)),
        ("vectorize", DictVectorizer()),
    ])))
    if "combined" in name:
        branches.append(("combined_chars", text_branch(combined_text, "char", (3, 5))))
    classifier = (
        LinearSVC(C=1.0, class_weight="balanced", random_state=42)
        if name.startswith("svc") else
        LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000, random_state=42)
    )
    pair_weight = 3.0 if "strong" in name else 1.0
    return Pipeline([
        ("features", FeatureUnion(branches, transformer_weights={"pair": pair_weight})),
        ("classifier", classifier),
    ])


def evaluate_cv(name, records, folds):
    true = [record["label"] for record in records]
    groups = [record["job_id"] for record in records]
    predictions = [None] * len(records)
    for train_ids, valid_ids in folds.split(records, true, groups):
        model = make_model(name)
        model.fit([records[i] for i in train_ids], [true[i] for i in train_ids])
        guesses = model.predict([records[i] for i in valid_ids])
        for index, guess in zip(valid_ids, guesses):
            predictions[index] = int(guess)
    assert all(guess is not None for guess in predictions)
    result = {
        "accuracy": accuracy_score(true, predictions),
        "macro_f1": f1_score(true, predictions, average="macro"),
    }
    for cohort, indices in (
        ("catalog", [i for i, record in enumerate(records) if "_catalog_" in record["pair_id"]]),
        ("original", [i for i, record in enumerate(records) if "_catalog_" not in record["pair_id"]]),
    ):
        if indices:
            result[f"{cohort}_accuracy"] = accuracy_score(
                [true[i] for i in indices], [predictions[i] for i in indices]
            )
            result[f"{cohort}_macro_f1"] = f1_score(
                [true[i] for i in indices], [predictions[i] for i in indices],
                average="macro",
            )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="save the trained model after evaluation")
    args = parser.parse_args()

    records = load_records()
    dev = [record for record in records if record["split"] == "dev"]
    test = [record for record in records if record["split"] == "test"]
    assert dev and test
    assert not ({record["job_id"] for record in dev} & {record["job_id"] for record in test})

    candidates = (
        "svc_text_pair", "svc_text_pair_strong", "svc_text_pair_combined",
        "logreg_text_pair", "logreg_text_pair_strong", "logreg_text_pair_combined",
    )
    folds = GroupKFold(n_splits=5)
    scores = {}
    for name in candidates:
        scores[name] = evaluate_cv(name, dev, folds)
        print(
            f"CV {name}: accuracy={scores[name]['accuracy']:.3f} "
            f"macro-F1={scores[name]['macro_f1']:.3f} "
            f"original-accuracy={scores[name].get('original_accuracy', 0):.3f}",
            flush=True,
        )

    winner = max(candidates, key=lambda name: (scores[name]["macro_f1"], scores[name]["accuracy"]))
    model = make_model(winner)
    model.fit(dev, [record["label"] for record in dev])
    actual = [record["label"] for record in test]
    predicted = [int(value) for value in model.predict(test)]
    print(f"Selected on dev: {winner}")
    print(f"TEST accuracy={accuracy_score(actual, predicted):.3f} macro-F1={f1_score(actual, predicted, average='macro'):.3f}")
    print(classification_report(actual, predicted, labels=[0, 1, 2], digits=3, zero_division=0))
    print("Confusion matrix (rows=actual, columns=predicted):")
    print(confusion_matrix(actual, predicted, labels=[0, 1, 2]))
    for language in ("ar", "en"):
        indices = [index for index, record in enumerate(test) if record["language"] == language]
        if indices:
            print(f"TEST {language}: n={len(indices)} accuracy={accuracy_score([actual[i] for i in indices], [predicted[i] for i in indices]):.3f}")
    print("Test label counts:", dict(sorted(Counter(actual).items())))
    print("Errors:", [(record["pair_id"], record["label"], guess)
                      for record, guess in zip(test, predicted) if record["label"] != guess])

    if args.save:
        import joblib

        destination = Path(__file__).parent / "trained_matcher.joblib"
        joblib.dump(model, destination)
        metadata = {
            "dataset_sha256": hashlib.sha256(
                (Path(__file__).parent / "dataset.csv").read_bytes()
            ).hexdigest(),
            "selected_model": winner,
            "development_pairs": len(dev),
            "development_jobs": len({record["job_id"] for record in dev}),
            "test_pairs": len(test),
            "test_jobs": len({record["job_id"] for record in test}),
            "grouped_cv": scores,
            "test_accuracy": accuracy_score(actual, predicted),
            "test_macro_f1": f1_score(actual, predicted, average="macro"),
        }
        (Path(__file__).parent / "trained_matcher_metrics.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("Saved", destination)


if __name__ == "__main__":
    main()
