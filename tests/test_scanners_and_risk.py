"""Unit tests for AtlasASM v2 scanners, risk engine, and finding triage."""

import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from scanners.dns_recon import detect_cdn_from_cname, detect_takeover_from_cname_and_body
from scanners.http_analyzer import (
    analyze_cookies,
    analyze_security_headers,
    redact_secret,
    scan_for_secrets,
)
from scanners.tech_detect import detect_stack_categorized
from risk_engine.scorer import score_asset


def test_cdn_detection_from_cname():
    assert detect_cdn_from_cname("app.example.com.cdn.cloudflare.net") == "Cloudflare"
    assert detect_cdn_from_cname("d123.cloudfront.net") == "AWS CloudFront"
    assert detect_cdn_from_cname("custom.origin.example.com") is None


def test_subdomain_takeover_detection():
    hit = detect_takeover_from_cname_and_body(
        cname="old-docs.github.io",
        has_a_record=True,
        body="<html>There isn't a GitHub Pages site here.</html>",
    )
    assert hit is not None
    assert hit["provider"] == "GitHub Pages"
    assert hit["confidence"] == "high"

    dangling = detect_takeover_from_cname_and_body(
        cname="legacy-app.herokuapp.com",
        has_a_record=False,
        body="",
    )
    assert dangling is not None
    assert dangling["confidence"] == "medium"

    safe = detect_takeover_from_cname_and_body(
        cname="www.example.com",
        has_a_record=True,
        body="Welcome",
    )
    assert safe is None


def test_security_headers_grading():
    full = analyze_security_headers({
        "Strict-Transport-Security": "max-age=31536000",
        "Content-Security-Policy": "default-src 'self'",
        "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Permissions-Policy": "geolocation=()",
    })
    assert full["grade"] == "A"
    assert full["missing"] == []

    weak = analyze_security_headers({"Server": "nginx/1.18.0", "X-Powered-By": "Express"})
    assert weak["grade"] == "F"
    assert len(weak["missing"]) == 6
    assert len(weak["leaking_headers"]) == 2


def test_cookie_security_audit():
    issues = analyze_cookies([
        "session=abc123; Path=/; HttpOnly; Secure; SameSite=Lax",
        "legacy_auth=xyz; Path=/",
    ], is_https=True)
    assert len(issues) == 1
    assert issues[0]["cookie"] == "legacy_auth"
    assert set(issues[0]["missing_flags"]) == {"HttpOnly", "Secure", "SameSite"}


def test_secret_scanning_and_redaction():
    dummy_stripe = "sk_" + "live_51H9xYzAbCdEfGhIjKlMnOpQr"
    sample = f'const aws = "AKIAIOSFODNN7EXAMPLE"; const stripe = "{dummy_stripe}";'
    findings = scan_for_secrets(sample, source="https://app.example.com/app.js")
    types = {f["type"] for f in findings}
    assert "AWS Access Key" in types
    assert "Stripe Live Secret Key" in types
    for f in findings:
        assert "****" in f["redacted_value"]
        assert "AKIAIOSFODNN7EXAMPLE" not in f["redacted_value"]
        assert dummy_stripe not in f["redacted_value"]
    assert redact_secret("short") == "****"


def test_categorized_stack_discovery():
    flat, stack = detect_stack_categorized(
        headers={"Server": "nginx", "X-Powered-By": "Express", "CF-RAY": "12345"},
        body='<div id="__next"></div><script src="/_next/static/chunk.js"></script>',
        httpx_tech=["React"],
    )
    assert "Next.js" in stack["frontend"]
    assert "React" in stack["frontend"]
    assert "Express" in stack["backend"]
    assert "Node.js" in stack["backend"]
    assert "Nginx" in stack["server"]
    assert "Cloudflare" in stack["cdn"]
    assert "Next.js" in flat


def test_risk_engine_no_false_positive_nginx_and_triage():
    # Plain healthy Nginx with good headers & valid TLS should score 0
    healthy = {
        "subdomain": "app.example.com",
        "status": "alive",
        "http_status_code": 200,
        "tech_stack": ["Nginx", "React"],
        "tls_info": {"tls_valid": True, "tls_self_signed": False},
        "tls_expiry_days": 60,
        "security_header_grade": "A",
        "cookie_issues": [],
        "exposed_secrets": [],
        "exposed_paths": [],
        "open_ports": [],
    }
    score, factors = score_asset(healthy)
    assert score == 0
    assert "outdated_nginx" not in factors

    # Exposed secrets + dev subdomain triggers critical score + multiplier
    risky = {
        **healthy,
        "subdomain": "dev-api.example.com",
        "exposed_secrets": [{"type": "AWS Access Key", "redacted_value": "AKIAIO****MPLE"}],
    }
    r_score, r_factors = score_asset(risky)
    assert r_score == 100
    assert "exposed_secrets_detected" in r_factors
    assert "context_dev_secrets_exposed" in r_factors

    # Marking exposed_secrets_detected as accepted_risk removes its score contribution
    triaged = {
        **risky,
        "finding_status": {"exposed_secrets_detected": "accepted_risk"},
    }
    t_score, _ = score_asset(triaged)
    assert t_score == 20  # only dev_staging_asset remains
