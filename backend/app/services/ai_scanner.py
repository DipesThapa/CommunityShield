from __future__ import annotations

import json
from math import exp
from pathlib import Path
from typing import Any

from ..schemas import PageFeatures, ScanResponse, Verdict
from ..settings import get_settings

WEIGHTS = {
    "base_score": 2.75,
    "mixed_content": 0.9,
    "cross_origin_forms": 1.1,
    "http_forms": 1.3,
    "password_inputs": 0.8,
    "obfuscated_scripts": 0.6,
    "fullscreen_requests": 0.4,
    "suspicious_inputs": 0.7,
    "blacklist_match": 2.0,
    "safe_browsing": 2.5,
}

TRAINING_PATH = Path(get_settings().reports_path).parent / "ai_training_samples.json"


def sigmoid(value: float) -> float:
    return 1 / (1 + exp(-value))


def evaluate_ai_signal(
    response: ScanResponse, features: PageFeatures | None, safe_browsing_hit: bool
) -> tuple[float | None, Verdict | None, str | None]:
    if features is None:
        return None, None, None

    feature_score = 0.0
    feature_score += WEIGHTS["base_score"] * (response.score / 100)
    feature_score += WEIGHTS["mixed_content"] * (1 if features.mixed_content else 0)
    feature_score += WEIGHTS["cross_origin_forms"] * min(features.cross_origin_forms, 3)
    feature_score += WEIGHTS["http_forms"] * min(features.http_forms, 3)
    feature_score += WEIGHTS["password_inputs"] * min(features.password_inputs, 2)
    feature_score += WEIGHTS["obfuscated_scripts"] * min(features.obfuscated_scripts, 3)
    feature_score += WEIGHTS["fullscreen_requests"] * (1 if features.fullscreen_requests else 0)
    feature_score += WEIGHTS["suspicious_inputs"] * min(features.suspicious_inputs, 4)
    feature_score += WEIGHTS["blacklist_match"] * (1 if response.blacklist_match else 0)
    feature_score += WEIGHTS["safe_browsing"] * (1 if safe_browsing_hit else 0)

    probability = sigmoid(feature_score)
    if probability >= 0.85:
        return probability, Verdict.DANGER, "AI model detected high-risk phishing pattern"
    if probability >= 0.6 and response.verdict is Verdict.SAFE:
        return probability, Verdict.CAUTION, "AI model flagged suspicious behaviour"
    return probability, None, None


def record_training_sample(
    url: str,
    response: ScanResponse,
    features: PageFeatures | None,
    ai_confidence: float | None,
) -> None:
    if features is None or ai_confidence is None:
        return
    TRAINING_PATH.parent.mkdir(parents=True, exist_ok=True)
    sample: dict[str, Any] = {
        "url": url,
        "verdict": response.verdict.value,
        "score": response.score,
        "features": features.dict(),
        "ai_confidence": ai_confidence,
    }
    existing: list[dict[str, Any]] = []
    if TRAINING_PATH.exists():
        try:
            existing = json.loads(TRAINING_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = []
    existing.append(sample)
    TRAINING_PATH.write_text(json.dumps(existing[-1000:], indent=2), encoding="utf-8")
