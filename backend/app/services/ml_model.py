from __future__ import annotations

import logging
from pathlib import Path
import joblib
import numpy as np

MODEL_PATH = Path("app/models/url_classifier.joblib")
logger = logging.getLogger(__name__)

_weights: np.ndarray | None = None
_bias: float = 0.0
_tokens: list[str] = []


def load_model() -> None:
    global _weights, _bias, _tokens
    if _weights is not None:
        return
    if not MODEL_PATH.exists():
        logger.info("URL classifier model not found; skipping ML inference")
        return
    payload = joblib.load(MODEL_PATH)
    _weights = np.array(payload.get("weights"))
    _bias = float(payload.get("bias", 0.0))
    _tokens = payload.get("tokens", [])


def _extract_features(url: str) -> np.ndarray:
    url_lower = url.lower()
    length = len(url_lower)
    digit_count = sum(c.isdigit() for c in url_lower)
    hyphen_count = url_lower.count("-")
    subdomain_count = url_lower.count(".")
    has_ip = url_lower.replace(".", "").isdigit()
    features = [
        length / 200.0,
        digit_count / max(length, 1),
        hyphen_count / max(subdomain_count + 1, 1),
        subdomain_count / 10.0,
        1.0 if has_ip else 0.0,
    ]
    for token in _tokens:
        features.append(1.0 if token in url_lower else 0.0)
    return np.array(features)


def predict_probability(url: str) -> float | None:
    load_model()
    if _weights is None:
        return None
    features = _extract_features(url)
    logits = float(features @ _weights + _bias)
    prob = 1 / (1 + np.exp(-logits))
    return float(prob)
