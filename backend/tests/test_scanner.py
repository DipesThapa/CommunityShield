from app.schemas import PageFeatures, ScanRequest, Verdict
from app.services.scanner import URLScanner


def test_blacklist_hit_marks_danger():
    scanner = URLScanner()
    response = scanner.scan(ScanRequest(url="https://hmrc-refund-secure.com/login"))
    assert response.verdict == Verdict.DANGER
    assert response.blacklist_match is True


def test_keyword_hit_flags_caution():
    scanner = URLScanner()
    response = scanner.scan(ScanRequest(url="https://delivery-alerts.example/top"))
    assert response.verdict in {Verdict.CAUTION, Verdict.DANGER}
    assert any("delivery" in reason.lower() for reason in response.reasons)


def test_safe_site_remains_safe():
    scanner = URLScanner()
    response = scanner.scan(ScanRequest(url="https://www.gov.uk"))
    assert response.verdict == Verdict.SAFE
    assert response.score < 40


def test_generic_keywords_raise_risk():
    scanner = URLScanner()
    response = scanner.scan(ScanRequest(url="https://secure-login-update.co.uk/account"))
    assert response.verdict in {Verdict.CAUTION, Verdict.DANGER}
    assert any("secure" in reason.lower() or "login" in reason.lower() for reason in response.reasons)


def test_punycode_and_query_penalties():
    scanner = URLScanner()
    response = scanner.scan(ScanRequest(url="https://xn--bank-secure-9sb.example/login?session=abc"))
    assert response.verdict in {Verdict.CAUTION, Verdict.DANGER}
    joined = " ".join(response.reasons).lower()
    assert "punycode" in joined or "hyphen" in joined


def test_page_features_increase_risk():
    scanner = URLScanner()
    features = PageFeatures(
        mixed_content=True,
        cross_origin_forms=1,
        password_inputs=1,
        suspicious_inputs=2,
    )
    response = scanner.scan(
        ScanRequest(url="https://unknown-gov-updates.com/login", features=features)
    )
    assert response.verdict in {Verdict.CAUTION, Verdict.DANGER}
    assert any("insecure" in reason.lower() for reason in response.reasons)
