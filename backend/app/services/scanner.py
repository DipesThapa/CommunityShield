from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qsl, urlparse

from ..schemas import PageFeatures, ScanRequest, ScanResponse, Verdict
from ..settings import get_settings


@dataclass
class RuleHit:
    severity: int
    reason: str


class URLScanner:
    def __init__(self, blacklist_path: str | None = None) -> None:
        settings = get_settings()
        path = pathlib.Path(blacklist_path or settings.blacklist_path)
        with path.open("r", encoding="utf-8") as handle:
            self.data: dict[str, Any] = json.load(handle)
        self.dangerous_domains = {
            domain.lower() for domain in self.data.get("dangerous_domains", [])
        }
        self.keyword_rules = self.data.get("keyword_rules", [])
        self.suspicious_tlds = self.data.get("suspicious_tlds", [])
        self.brand_mismatches = self.data.get("brand_mismatches", [])
        self.critical_allowlist = self.data.get("critical_allowlist", [])
        self.generic_keywords = self.data.get("generic_keywords", [])
        self.suspicious_subdomains = self.data.get("suspicious_subdomains", [])
        self.query_indicators = self.data.get("query_indicators", [])
        self.punycode_penalty = int(self.data.get("punycode_penalty", 30))
        self.hyphen_threshold = int(self.data.get("hyphen_threshold", 4))
        self.hyphen_penalty = int(self.data.get("hyphen_penalty", 20))

    def scan(self, payload: ScanRequest) -> ScanResponse:
        parsed = urlparse(str(payload.url))
        hostname = (parsed.hostname or "").lower()
        score = 0
        reasons: list[str] = []
        blacklist_hit = False
        features = payload.features or PageFeatures()

        if not hostname:
            return ScanResponse(
                url=payload.url,
                verdict=Verdict.CAUTION,
                score=60,
                reasons=["Missing hostname"],
                blacklist_match=False,
            )

        if self._domain_match(hostname):
            blacklist_hit = True
            score = max(score, 90)
            reasons.append("Matches known UK scam domain")

        keyword_hits = self._keyword_hits(hostname, parsed.path or "")
        for hit in keyword_hits:
            score += hit.severity
            reasons.append(hit.reason)

        if parsed.hostname:
            score += self._tld_penalty(parsed.hostname)
            subdomain_hit = self._suspicious_subdomain(parsed.hostname)
            if subdomain_hit:
                score += subdomain_hit.severity
                reasons.append(subdomain_hit.reason)
            structural_penalties = self._structural_penalties(parsed.hostname)
            for penalty in structural_penalties:
                score += penalty.severity
                reasons.append(penalty.reason)

        brand_hit = self._brand_mismatch(hostname)
        if brand_hit:
            score += brand_hit.severity
            reasons.append(brand_hit.reason)

        generic_hits = self._generic_keyword_hits(hostname, parsed.path or "")
        for hit in generic_hits:
            score += hit.severity
            reasons.append(hit.reason)

        query_hits = self._query_hits(parsed.query or "")
        for hit in query_hits:
            score += hit.severity
            reasons.append(hit.reason)

        score += self._score_page_features(features, hostname, parsed.scheme or "", reasons)

        score = min(score, 100)
        verdict = self._to_verdict(score, blacklist_hit)
        if verdict is Verdict.SAFE and not reasons:
            reasons.append("No suspicious signals detected")

        return ScanResponse(
            url=payload.url,
            verdict=verdict,
            score=score,
            reasons=reasons,
            blacklist_match=blacklist_hit,
        )

    def _domain_match(self, hostname: str) -> bool:
        if hostname in self.dangerous_domains:
            return True
        return any(hostname.endswith(f".{domain}") for domain in self.dangerous_domains)

    def _keyword_hits(self, hostname: str, path: str) -> list[RuleHit]:
        text = f"{hostname}{path}".lower()
        hits: list[RuleHit] = []
        for rule in self.keyword_rules:
            keyword = rule.get("keyword")
            if keyword and keyword in text:
                severity = int(rule.get("severity", 40))
                reason = rule.get("notes") or f"Keyword '{keyword}' present"
                hits.append(RuleHit(severity=severity, reason=reason))
        return hits

    def _generic_keyword_hits(self, hostname: str, path: str) -> list[RuleHit]:
        text = f"{hostname}{path}".lower()
        hits: list[RuleHit] = []
        for rule in self.generic_keywords:
            keyword = rule.get("keyword")
            if keyword and keyword in text:
                severity = int(rule.get("severity", 30))
                reason = rule.get("notes") or f"Suspicious keyword '{keyword}' present"
                hits.append(RuleHit(severity=severity, reason=reason))
        return hits

    def _query_hits(self, query: str) -> list[RuleHit]:
        hits: list[RuleHit] = []
        if not query:
            return hits
        tokens = " ".join(f"{k}={v}" for k, v in parse_qsl(query, keep_blank_values=True)).lower()
        for rule in self.query_indicators:
            keyword = rule.get("keyword")
            if keyword and keyword in tokens:
                severity = int(rule.get("severity", 20))
                reason = rule.get("notes") or f"Suspicious query token '{keyword}'"
                hits.append(RuleHit(severity=severity, reason=reason))
        return hits

    def _tld_penalty(self, hostname: str) -> int:
        for tld in self.suspicious_tlds:
            if hostname.endswith(tld):
                return 25
        return 0

    def _suspicious_subdomain(self, hostname: str) -> RuleHit | None:
        parts = hostname.split(".")
        for rule in self.suspicious_subdomains:
            keyword = rule.get("keyword")
            if not keyword:
                continue
            if any(keyword in part for part in parts[:-1]):  # exclude TLD only
                severity = int(rule.get("severity", 30))
                return RuleHit(severity=severity, reason=f"Suspicious subdomain '{keyword}'")
        return None

    def _structural_penalties(self, hostname: str) -> list[RuleHit]:
        penalties: list[RuleHit] = []
        if self.punycode_penalty and any(part.startswith("xn--") for part in hostname.split(".")):
            penalties.append(
                RuleHit(
                    severity=self.punycode_penalty,
                    reason="Punycode domain detected",
                )
            )
        hyphen_count = hostname.count("-")
        if self.hyphen_threshold and hyphen_count >= self.hyphen_threshold:
            penalties.append(
                RuleHit(
                    severity=self.hyphen_penalty,
                    reason="Excessive hyphen usage",
                )
            )
        return penalties

    def _brand_mismatch(self, hostname: str) -> RuleHit | None:
        for rule in self.brand_mismatches:
            brand = rule.get("brand")
            allowed = rule.get("allowed_domains", [])
            if not brand or brand not in hostname:
                continue
            if any(hostname.endswith(domain) for domain in allowed):
                continue
            return RuleHit(
                severity=40,
                reason=f"Brand reference '{brand}' outside approved domain",
            )
        return None

    def _to_verdict(self, score: int, blacklist_hit: bool) -> Verdict:
        if blacklist_hit or score >= 70:
            return Verdict.DANGER
        if score >= 40:
            return Verdict.CAUTION
        return Verdict.SAFE

    def _score_page_features(
        self, features: PageFeatures, hostname: str, scheme: str, reasons: list[str]
    ) -> int:
        score = 0
        if features.mixed_content and scheme == "https":
            score += 20
            reasons.append("Loads insecure assets on HTTPS page")
        if features.cross_origin_forms:
            score += min(features.cross_origin_forms * 10, 30)
            reasons.append("Form posts credentials to another domain")
        if features.http_forms:
            score += min(features.http_forms * 15, 30)
            reasons.append("Form submits over insecure HTTP")
        if features.password_inputs and scheme != "https":
            score += 30
            reasons.append("Password field delivered over HTTP")
        if features.obfuscated_scripts:
            score += min(features.obfuscated_scripts * 5, 25)
            reasons.append("Obfuscated scripts detected")
        if features.fullscreen_requests:
            score += 10
            reasons.append("Page attempting fullscreen, potentially masking address bar")
        if features.suspicious_inputs:
            score += min(features.suspicious_inputs * 5, 25)
            reasons.append("Suspicious input fields detected")

        critical_hit = self._critical_allowlist_violation(hostname, features)
        if critical_hit:
            score += critical_hit.severity
            reasons.append(critical_hit.reason)
        return score

    def _critical_allowlist_violation(self, hostname: str, features: PageFeatures) -> RuleHit | None:
        if not features.password_inputs:
            return None
        allowed = False
        for entry in self.critical_allowlist:
            for domain in entry.get("domains", []):
                if hostname.endswith(domain):
                    allowed = True
                    break
            if allowed:
                break
        if allowed:
            return None
        keywords = ["gov", "bank", "hmrc", "nhs", "tax", "benefit"]
        if any(keyword in hostname for keyword in keywords):
            return RuleHit(
                severity=50,
                reason="Credential form outside approved high-risk domain",
            )
        return None


scanner = URLScanner()
