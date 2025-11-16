#!/usr/bin/env python3
"""Train a lightweight ML model from phishing feeds."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import joblib
import numpy as np

FEEDS_DIR = Path(__file__).resolve().parents[1] / "app" / "data" / "feeds"
MODEL_PATH = Path(__file__).resolve().parents[1] / "app" / "models" / "url_classifier.joblib"
MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

SAFE_DOMAINS = [
    "gov.uk",
    "service.gov.uk",
    "police.uk",
    "nhs.uk",
    "nhs.net",
    "barclays.co.uk",
    "natwest.com",
    "hsbc.co.uk",
    "lloydsbank.com",
    "bbc.co.uk",
    "guardian.co.uk",
    "amazon.co.uk",
    "ebay.co.uk",
    "monzo.com",
    "revolut.com",
]

SUSPICIOUS_TOKENS = ["login", "secure", "update", "verify", "bank", "gov", "otp", "token"]


def load_feed(name: str) -> list[str]:
    path = FEEDS_DIR / name
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    if isinstance(data, list):
        return [item for item in data if isinstance(item, str)]
    return []


def generate_safe_urls() -> list[str]:
    urls = []
    for domain in SAFE_DOMAINS:
        urls.append(f"https://{domain}/")
        urls.append(f"https://www.{domain}/login")
    return urls


def token_features(url: str) -> list[int]:
    url_lower = url.lower()
    return [1 if token in url_lower else 0 for token in SUSPICIOUS_TOKENS]


def extract_features(url: str) -> list[float]:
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
    features.extend(token_features(url_lower))
    return features


def build_dataset() -> tuple[np.ndarray, np.ndarray]:
    phishing_urls: list[str] = []
    for filename in ["openphish.json", "phishstats.json", "urlhaus.json"]:
        phishing_urls.extend(load_feed(filename))

    safe_urls = generate_safe_urls()
    min_len = min(len(phishing_urls), len(safe_urls)) or len(safe_urls)
    phishing_urls = phishing_urls[:min_len]
    safe_urls = safe_urls[:min_len]

    X = np.array([extract_features(url) for url in phishing_urls + safe_urls])
    y = np.array([1] * len(phishing_urls) + [0] * len(safe_urls))
    return X, y


def train_model() -> None:
    X, y = build_dataset()
    if len(X) < 10:
        print("Not enough data to train model")
        return
    n_features = X.shape[1]
    weights = np.zeros(n_features)
    bias = 0.0
    epochs = 500
    lr = 0.1

    for _ in range(epochs):
        logits = X @ weights + bias
        preds = 1 / (1 + np.exp(-logits))
        error = preds - y
        grad_w = X.T @ error / len(y)
        grad_b = np.mean(error)
        weights -= lr * grad_w
        bias -= lr * grad_b

    logits = X @ weights + bias
    preds = (1 / (1 + np.exp(-logits))) >= 0.5
    acc = (preds == y).mean()
    joblib.dump({"weights": weights, "bias": bias, "tokens": SUSPICIOUS_TOKENS}, MODEL_PATH)
    print(f"Model trained with accuracy {acc:.2f}; saved to {MODEL_PATH}")


def main() -> None:
    train_model()


if __name__ == "__main__":
    main()
