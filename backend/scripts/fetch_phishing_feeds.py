#!/usr/bin/env python3
"""Fetch phishing datasets from OpenPhish, PhishStats, URLHaus, and UCI."""
from __future__ import annotations

import csv
import io
import json
import os
import zipfile
from pathlib import Path

import httpx

DATA_DIR = Path(__file__).resolve().parents[1] / "app" / "data" / "feeds"
OPENPHISH_URL = "https://openphish.com/feed.txt"
PHISHSTATS_URL = "https://phishstats.info:2096/api/phishing?_limit=500"
URLHAUS_URL = "https://urlhaus.abuse.ch/downloads/csv_recent/"
UCI_DATA_URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00327/PhishingWebsitesData.zip"

DATA_DIR.mkdir(parents=True, exist_ok=True)


def fetch_openphish() -> list[str]:
    response = httpx.get(OPENPHISH_URL, timeout=15.0, follow_redirects=True)
    response.raise_for_status()
    return [line.strip() for line in response.text.splitlines() if line.strip()]


def fetch_phishstats() -> list[str]:
    try:
        response = httpx.get(PHISHSTATS_URL, timeout=30.0)
        response.raise_for_status()
        body = response.json()
        return [entry.get("url") for entry in body if entry.get("url")]
    except httpx.HTTPError as exc:
        print(f"PhishStats unavailable: {exc}")
        return []


def fetch_urlhaus() -> list[str]:
    response = httpx.get(URLHAUS_URL, timeout=30.0)
    response.raise_for_status()
    urls: list[str] = []
    for line in response.text.splitlines():
        if line.startswith("#") or not line:
            continue
        row = line.split(",")
        if len(row) >= 3:
            urls.append(row[2])
    return urls


def fetch_uci_dataset() -> list[dict[str, str]]:
    try:
        response = httpx.get(UCI_DATA_URL, timeout=60.0)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        print(f"UCI dataset unavailable: {exc}")
        return []

    zip_buffer = io.BytesIO(response.content)
    with zipfile.ZipFile(zip_buffer, "r") as zf:
        for name in zf.namelist():
            if name.lower().endswith("training dataset.arff"):
                with zf.open(name) as file:
                    content = file.read().decode("utf-8", errors="ignore")
                    samples: list[dict[str, str]] = []
                    for line in content.splitlines():
                        if not line or line.startswith("@"):
                            continue
                        parts = line.split(",")
                        samples.append({"features": parts[:-1], "label": parts[-1]})
                    return samples
    return []


def write_json(filename: str, payload) -> None:
    path = DATA_DIR / filename
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved {path}")


def main() -> None:
    write_json("openphish.json", fetch_openphish())
    write_json("phishstats.json", fetch_phishstats())
    write_json("urlhaus.json", fetch_urlhaus())
    write_json("uci_phishing_dataset.json", fetch_uci_dataset())


if __name__ == "__main__":
    main()
