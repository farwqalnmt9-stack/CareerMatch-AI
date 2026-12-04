"""Text and pair features for the offline resume/job classifier."""

import re

from .skills import normalize


WORD = re.compile(r"[\w]+", re.UNICODE)
NEGATION = re.compile(
    r"\b(?:no|not|never|without|lack|lacking|لم|لا|ليس|لست|بدون|غير)\b",
    re.IGNORECASE,
)
EXPLICIT_GAP = re.compile(
    r"\b(?:no experience|without experience|never worked|have not worked|"
    r"لم اعمل|لم اشتغل|ليس لدي خبره|لا املك خبره|لا امتلك خبره|بدون خبره)\b",
    re.IGNORECASE,
)


def resume_text(records):
    return [normalize(record["resume_text"]) for record in records]


def combined_text(records):
    return [
        f"job {normalize(record['job_title'])} {normalize(record['job_description'])} "
        f"resume {normalize(record['resume_text'])}"
        for record in records
    ]


def _tokens(text):
    return set(WORD.findall(normalize(text)))


def pair_features(records):
    features = []
    for record in records:
        resume = normalize(record["resume_text"])
        job = normalize(record["job_description"])
        title = normalize(record["job_title"])
        resume_words = _tokens(resume)
        job_words = _tokens(job)
        title_words = _tokens(title)
        job_overlap = len(resume_words & job_words)
        title_overlap = len(resume_words & title_words)
        features.append({
            "job_coverage": job_overlap / max(1, len(job_words)),
            "resume_coverage": job_overlap / max(1, len(resume_words)),
            "title_coverage": title_overlap / max(1, len(title_words)),
            "negations": min(len(NEGATION.findall(resume)), 3) / 3,
            "explicit_gap": float(bool(EXPLICIT_GAP.search(resume))),
            "length_ratio": min(len(resume) / max(1, len(job)), 3) / 3,
        })
    return features
