"""HTTP security header analysis, cookie auditing, sensitive path probing, and secret scanning."""

import logging
import re
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

# Required / recommended HTTP security headers
_SECURITY_HEADERS = [
    "strict-transport-security",
    "content-security-policy",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
]

# High-confidence secret patterns (label, compiled regex)
_SECRET_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("AWS Access Key", re.compile(r"\b(AKIA[0-9A-Z]{16})\b")),
    ("Stripe Live Secret Key", re.compile(r"\b(sk_live_[0-9a-zA-Z]{20,})\b")),
    ("Stripe Restricted Key", re.compile(r"\b(rk_live_[0-9a-zA-Z]{20,})\b")),
    ("GitHub Token", re.compile(r"\b(gh[pousr]_[0-9a-zA-Z]{30,}|github_pat_[0-9a-zA-Z_]{30,})\b")),
    ("Google API Key", re.compile(r"\b(AIza[0-9A-Za-z\-_]{35})\b")),
    ("Slack Webhook", re.compile(r"(https://hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]+)")),
    ("Private Key Block", re.compile(r"(-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)")),
    ("Bearer/JWT Token", re.compile(r"\b(eyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,})\b")),
]

# Sensitive paths to verify with content signatures (path, finding_key, signature_fn)
_SENSITIVE_PATHS: list[tuple[str, str, callable]] = [
    (
        "/.git/HEAD",
        "git_exposed",
        lambda body, ct: "ref: refs/" in body or body.strip().startswith("ref:"),
    ),
    (
        "/.env",
        "env_file_exposed",
        lambda body, ct: any(
            k in body for k in ("DB_PASSWORD=", "APP_KEY=", "SECRET_KEY=", "AWS_ACCESS_KEY_ID=", "DATABASE_URL=")
        )
        and "<html" not in body.lower()[:200],
    ),
    (
        "/swagger-ui.html",
        "swagger_api_exposed",
        lambda body, ct: "swagger-ui" in body.lower() or "openapi" in body.lower(),
    ),
    (
        "/openapi.json",
        "swagger_api_exposed",
        lambda body, ct: '"openapi"' in body or '"swagger"' in body,
    ),
    (
        "/actuator/health",
        "actuator_exposed",
        lambda body, ct: '"status"' in body and "json" in ct.lower(),
    ),
]


def redact_secret(value: str) -> str:
    """Redact the middle of a secret so raw credentials are never stored."""
    if len(value) <= 10:
        return "****"
    return f"{value[:6]}****{value[-4:]}"


def analyze_security_headers(headers: dict) -> dict:
    """Evaluate HTTP security headers and information-leaking headers."""
    h = {k.lower(): str(v) for k, v in (headers or {}).items()}
    present: list[str] = []
    missing: list[str] = []

    for header in _SECURITY_HEADERS:
        if header in h and h[header].strip():
            present.append(header)
        else:
            missing.append(header)

    leaking: list[str] = []
    for leak_hdr in ("server", "x-powered-by", "x-aspnet-version", "x-aspnetmvc-version"):
        if leak_hdr in h and h[leak_hdr].strip():
            leaking.append(f"{leak_hdr}: {h[leak_hdr].strip()[:60]}")

    score_count = len(present)
    if score_count == 6:
        grade = "A"
    elif score_count >= 4:
        grade = "B"
    elif score_count >= 2:
        grade = "C"
    elif score_count == 1:
        grade = "D"
    else:
        grade = "F"

    return {
        "grade": grade,
        "present": present,
        "missing": missing,
        "leaking_headers": leaking,
    }


def analyze_cookies(set_cookie_headers: list[str], is_https: bool = True) -> list[dict]:
    """Audit Set-Cookie headers for missing security flags."""
    issues: list[dict] = []
    for raw in set_cookie_headers or []:
        parts = [p.strip() for p in raw.split(";") if p.strip()]
        if not parts:
            continue
        name = parts[0].split("=", 1)[0].strip()
        flags_lower = {p.lower().split("=", 1)[0]: p for p in parts[1:]}

        missing_flags: list[str] = []
        if "httponly" not in flags_lower:
            missing_flags.append("HttpOnly")
        if is_https and "secure" not in flags_lower:
            missing_flags.append("Secure")
        if "samesite" not in flags_lower:
            missing_flags.append("SameSite")

        if missing_flags:
            issues.append({
                "cookie": name[:60],
                "missing_flags": missing_flags,
            })
    return issues


def scan_for_secrets(text: str, source: str = "html") -> list[dict]:
    """Scan response text for exposed API keys or tokens, returning redacted matches."""
    if not text:
        return []
    findings: list[dict] = []
    seen: set[tuple[str, str]] = set()
    snippet = text[:250_000]  # cap per-response scan size

    for label, pattern in _SECRET_PATTERNS:
        for match in pattern.findall(snippet):
            raw = match if isinstance(match, str) else match[0]
            redacted = redact_secret(raw)
            key = (label, redacted)
            if key not in seen:
                seen.add(key)
                findings.append({
                    "type": label,
                    "redacted_value": redacted,
                    "source": source,
                })
    return findings


async def inspect_http_surface(
    host: str,
    scheme: str = "https",
    timeout: float = 6.0,
) -> Optional[dict]:
    """Fetch root page + probe sensitive paths for headers, cookies, body, and secrets."""
    base_url = f"{scheme}://{host}"
    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            verify=False,  # TLS validity is separately inspected by tls_inspector
            headers={"User-Agent": "AtlasASM-SecurityMonitor/2.0"},
        ) as client:
            resp = await client.get(base_url)
            headers_dict = dict(resp.headers)
            set_cookies = resp.headers.get_list("set-cookie")
            body = resp.text or ""

            header_analysis = analyze_security_headers(headers_dict)
            cookie_issues = analyze_cookies(set_cookies, is_https=(resp.url.scheme == "https"))
            secrets = scan_for_secrets(body, source=str(resp.url))

            # Probe verified sensitive paths
            exposed_paths: list[dict] = []
            for path, finding_key, check_fn in _SENSITIVE_PATHS:
                try:
                    p_resp = await client.get(f"{base_url}{path}", follow_redirects=False)
                    if p_resp.status_code == 200:
                        ct = p_resp.headers.get("content-type", "")
                        p_body = p_resp.text or ""
                        if check_fn(p_body, ct):
                            exposed_paths.append({
                                "path": path,
                                "finding": finding_key,
                                "status_code": p_resp.status_code,
                            })
                            # Also scan exposed .env / config for secrets
                            if path == "/.env":
                                secrets.extend(scan_for_secrets(p_body, source=f"{base_url}{path}"))
                except Exception:
                    continue

            return {
                "url": str(resp.url),
                "status_code": resp.status_code,
                "headers": headers_dict,
                "body": body[:50_000],
                "security_headers": header_analysis,
                "cookie_issues": cookie_issues,
                "exposed_secrets": secrets,
                "exposed_paths": exposed_paths,
            }
    except Exception as exc:
        logger.debug("HTTP surface inspection failed for %s://%s: %s", scheme, host, exc)
        return None
