from __future__ import annotations

import json
import threading
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ..schemas import (
    ModerationUpdate,
    Report,
    ReportCreate,
    ReportStatus,
    ReportTrendingItem,
)
from ..settings import get_settings


class ReportStore:
    def __init__(self, path: str | None = None) -> None:
        settings = get_settings()
        self.path = Path(path or settings.reports_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(json.dumps({"reports": []}, indent=2), encoding="utf-8")
        self._lock = threading.Lock()

    def _load(self) -> list[dict[str, Any]]:
        with self.path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload.get("reports", [])

    def _write(self, reports: list[dict[str, Any]]) -> None:
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump({"reports": reports}, handle, indent=2)

    def list_reports(self, status: ReportStatus | None = None) -> list[Report]:
        reports = self._load()
        if status:
            reports = [report for report in reports if report["status"] == status.value]
        return [Report(**report) for report in sorted(reports, key=lambda r: r["created_at"], reverse=True)]

    def create_report(self, payload: ReportCreate) -> Report:
        now = datetime.now(timezone.utc).isoformat()
        entry = {
            "id": str(uuid.uuid4()),
            "url": str(payload.url),
            "description": payload.description,
            "reporter_email": payload.reporter_email,
            "evidence_url": str(payload.evidence_url) if payload.evidence_url else None,
            "tags": payload.tags or [],
            "status": ReportStatus.PENDING.value,
            "verdict": payload.verdict,
            "moderator_notes": None,
            "created_at": now,
            "updated_at": now,
        }
        with self._lock:
            reports = self._load()
            reports.append(entry)
            self._write(reports)
        return Report(**entry)

    def update_report(self, report_id: str, payload: ModerationUpdate) -> Report:
        updated_report = None
        with self._lock:
            reports = self._load()
            for report in reports:
                if report["id"] == report_id:
                    report["status"] = payload.status.value
                    report["moderator_notes"] = payload.moderator_notes
                    report["updated_at"] = datetime.now(timezone.utc).isoformat()
                    updated_report = report
                    break
            else:
                raise ValueError("Report not found")
            self._write(reports)
        return Report(**updated_report)

    def trending(self, limit: int = 5) -> list[ReportTrendingItem]:
        reports = self._load()
        approved = [report for report in reports if report["status"] == ReportStatus.APPROVED.value]
        if not approved:
            return []

        domain_buckets: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"count": 0, "latest": None, "tags": set()}
        )
        for report in approved:
            hostname = urlparse(report["url"]).hostname or report["url"]
            bucket = domain_buckets[hostname]
            bucket["count"] += 1
            bucket["tags"].update(report.get("tags") or [])
            if not bucket["latest"] or report["updated_at"] > bucket["latest"]["updated_at"]:
                bucket["latest"] = report

        top_domains = Counter({domain: meta["count"] for domain, meta in domain_buckets.items()})
        result: list[ReportTrendingItem] = []
        for domain, _ in top_domains.most_common(limit):
            meta = domain_buckets[domain]
            latest = meta["latest"]
            result.append(
                ReportTrendingItem(
                    domain=domain,
                    report_count=meta["count"],
                    latest_url=latest["url"],
                    tags=sorted(meta["tags"]),
                    last_reported_at=latest["updated_at"],
                )
            )
        return result


report_store = ReportStore()
