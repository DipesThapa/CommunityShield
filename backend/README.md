# CommunityShield Backend (Phase 1)

FastAPI service that classifies URLs as `safe`, `caution`, or `danger` using a curated UK scam blacklist plus lightweight heuristics.

## Getting Started

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Project Structure

```
backend/
├── app/
│   ├── data/                # Static threat intelligence files
│   ├── services/            # Scanner/business logic modules
│   ├── __init__.py
│   ├── main.py              # FastAPI entrypoint
│   ├── schemas.py           # Pydantic models
│   └── settings.py          # Config helpers
├── tests/                   # Pytest suite
├── requirements.txt
└── README.md
```

## API

- `GET /health`: Liveness check.
- `POST /scan {"url": "https://example.com"}` → `{ "verdict": "safe", "score": 12, "reasons": [] }`

Scores range from 0–100. Thresholds:
- `danger`: score ≥ 70 or explicit blacklist hit.
- `caution`: 40–69.
- `safe`: < 40.
