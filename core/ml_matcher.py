"""Load the locally trained classifier and predict a three-level job fit."""

import logging
from functools import lru_cache
from pathlib import Path

import joblib


LOGGER = logging.getLogger(__name__)
MODEL_PATH = Path(__file__).resolve().parents[1] / "evaluation" / "trained_matcher.joblib"


@lru_cache(maxsize=1)
def _load_model():
    if not MODEL_PATH.is_file():
        return None
    return joblib.load(MODEL_PATH)


def model_available():
    return MODEL_PATH.is_file()


def predict_fit(title, resume, job):
    """Return 0/1/2, or None if the model is unavailable or unreadable."""
    try:
        model = _load_model()
        if model is None:
            return None
        return int(model.predict([{
            "job_title": title,
            "job_description": job,
            "resume_text": resume,
        }])[0])
    except (OSError, ValueError, ImportError, AttributeError) as error:
        LOGGER.warning("Local match model unavailable: %s", error)
        return None
