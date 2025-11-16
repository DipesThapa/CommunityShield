from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import (
    HealthResponse,
    ModerationUpdate,
    Report,
    ReportCreate,
    ReportStatus,
    ReportTrendingItem,
    ScanRequest,
    ScanResponse,
    Verdict,
)
from .services.ai_scanner import evaluate_ai_signal, record_training_sample
from .services.ml_model import predict_probability
from .services.safe_browsing import safe_browsing_client
from .services.scanner import scanner
from .services.report_store import report_store
from .settings import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name)

if settings.frontend_origin:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(settings.frontend_origin)],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse()


@app.post("/scan", response_model=ScanResponse)
async def scan(payload: ScanRequest) -> ScanResponse:
    response = scanner.scan(payload)
    safe_browsing_hit = False
    if await safe_browsing_client.is_malicious(str(response.url)):
        safe_browsing_hit = True
        updated = response.dict()
        updated["verdict"] = Verdict.DANGER
        reasons = updated.get("reasons", [])
        if "Flagged by Safe Browsing feed" not in reasons:
            reasons.append("Flagged by Safe Browsing feed")
        updated["reasons"] = reasons
        response = ScanResponse(**updated)

    ai_confidence, ai_verdict, ai_reason = evaluate_ai_signal(
        response, payload.features, safe_browsing_hit
    )

    if ai_verdict and response.verdict is not Verdict.DANGER:
        updated = response.dict()
        updated["verdict"] = ai_verdict
        reasons = updated.get("reasons", [])
        if ai_reason and ai_reason not in reasons:
            reasons.append(ai_reason)
        updated["reasons"] = reasons
        response = ScanResponse(**updated)

    if ai_confidence is not None:
        response = response.copy(update={"ai_confidence": round(ai_confidence, 4)})
    record_training_sample(str(response.url), response, payload.features, ai_confidence)

    ml_prob = predict_probability(str(response.url))
    if ml_prob is not None and ml_prob >= 0.9 and response.verdict is not Verdict.DANGER:
        reasons = list(response.reasons)
        reasons.append("ML classifier flagged this domain")
        response = response.copy(update={"verdict": Verdict.DANGER, "reasons": reasons, "ai_confidence": ml_prob})
    elif ml_prob is not None and ml_prob >= 0.7 and response.verdict is Verdict.SAFE:
        reasons = list(response.reasons)
        reasons.append("ML classifier detected suspicious pattern")
        response = response.copy(update={"verdict": Verdict.CAUTION, "reasons": reasons, "ai_confidence": ml_prob})

    return response


@app.post("/reports", response_model=Report, status_code=201)
async def create_report(payload: ReportCreate) -> Report:
    return report_store.create_report(payload)


@app.get("/reports", response_model=list[Report])
async def list_reports(status: ReportStatus | None = None) -> list[Report]:
    return report_store.list_reports(status)


@app.patch("/reports/{report_id}", response_model=Report)
async def update_report(report_id: str, payload: ModerationUpdate) -> Report:
    try:
        return report_store.update_report(report_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/alerts/trending", response_model=list[ReportTrendingItem])
async def trending_alerts(limit: int = 5) -> list[ReportTrendingItem]:
    return report_store.trending(limit)
