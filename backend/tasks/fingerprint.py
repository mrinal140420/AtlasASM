"""
HTTP fingerprinting & deep surface analysis task.

Combines ProjectDiscovery httpx (when available) with pure-Python DNS, TLS,
HTTP security header, cookie, categorized stack, sensitive path, and secret
scanners so the pipeline works reliably in both Docker and local environments.
"""

import asyncio
import json
import logging
import os
import sys
import tempfile
from typing import Optional

from database.connection import assets_collection

# Ensure project root is importable for scanners/
_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from scanners.dns_recon import resolve_domain_dns, detect_takeover_from_cname_and_body
from scanners.tls_inspector import inspect_tls
from scanners.http_analyzer import inspect_http_surface
from scanners.tech_detect import detect_stack_categorized

logger = logging.getLogger(__name__)

_TAG_PATTERNS: dict[str, list[str]] = {
    "admin": ["admin", "administrator", "panel", "dashboard", "backoffice"],
    "api": ["api", "rest", "graphql", "gateway"],
    "dev": ["dev", "develop", "development"],
    "staging": ["staging", "stage", "stg", "uat", "preprod", "pre-prod"],
    "mail": ["mail", "smtp", "imap", "pop3", "mx", "email", "webmail"],
    "vpn": ["vpn", "remote", "tunnel"],
    "cdn": ["cdn", "static", "assets", "media", "images"],
    "ci-cd": ["jenkins", "ci", "cd", "build", "deploy", "gitlab", "drone"],
    "monitoring": ["monitor", "monitoring", "grafana", "prometheus", "nagios", "zabbix"],
    "database": ["db", "database", "mysql", "postgres", "mongo", "redis", "elastic"],
}


def _auto_tag(subdomain: str) -> list[str]:
    tags: list[str] = []
    parts = subdomain.lower().replace(".", " ").replace("-", " ").split()
    for tag, patterns in _TAG_PATTERNS.items():
        for pattern in patterns:
            if pattern in parts:
                tags.append(tag)
                break
    return tags


async def _run_pd_httpx(subdomains: list[str]) -> dict[str, dict]:
    """Run pd-httpx if installed; return mapping of lowercase host -> result."""
    host_map: dict[str, dict] = {}
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".txt", prefix="atlas_httpx_")
    try:
        with os.fdopen(tmp_fd, "w") as f:
            f.write("\n".join(subdomains))

        try:
            proc = await asyncio.create_subprocess_exec(
                "pd-httpx",
                "-l", tmp_path,
                "-json", "-silent",
                "-sc", "-title", "-td", "-fr",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=180)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                logger.warning("pd-httpx timed out after 180s")
                return host_map

            for line in stdout.decode(errors="replace").strip().splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    host = data.get("input", data.get("host", "")).lower().strip()
                    tech = data.get("tech", data.get("technologies", []))
                    if isinstance(tech, str):
                        tech = [tech] if tech else []
                    if host:
                        host_map[host] = {
                            "status_code": data.get("status_code", data.get("status-code")),
                            "title": data.get("title", ""),
                            "tech": tech,
                            "final_url": data.get("url", data.get("final_url", "")),
                        }
                except json.JSONDecodeError:
                    continue
        except FileNotFoundError:
            logger.info("pd-httpx binary not found — using built-in httpx surface analyzer.")
        except Exception as exc:
            logger.warning("pd-httpx error (falling back to built-in analyzer): %s", exc)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    return host_map


async def _analyze_single_host(
    subdomain: str,
    httpx_result: Optional[dict],
    sem: asyncio.Semaphore,
    run_security_checks: bool = True,
) -> dict:
    """Run DNS, TLS, HTTP surface, stack, and takeover checks for one subdomain."""
    async with sem:
        dns_info = await resolve_domain_dns(subdomain)
        has_a = len(dns_info["ip_addresses"]) > 0

        tls_info = None
        http_info = None

        if run_security_checks and (has_a or dns_info["cname"] or httpx_result):
            tls_info, http_info = await asyncio.gather(
                inspect_tls(subdomain),
                inspect_http_surface(subdomain, scheme="https"),
            )
            # Fallback to HTTP if HTTPS connection failed
            if http_info is None:
                http_info = await inspect_http_surface(subdomain, scheme="http")

        # Determine liveness & status code
        status_code = None
        if httpx_result and httpx_result.get("status_code"):
            status_code = httpx_result["status_code"]
        elif http_info and http_info.get("status_code"):
            status_code = http_info["status_code"]

        is_alive = bool(status_code and 100 <= status_code < 600) or has_a
        status = "alive" if is_alive else "dead"

        title = (httpx_result or {}).get("title") or None
        body = (http_info or {}).get("body", "")
        headers = (http_info or {}).get("headers", {})
        httpx_tech = (httpx_result or {}).get("tech", [])

        flat_tech, service_stack = detect_stack_categorized(
            headers=headers,
            body=body,
            httpx_tech=httpx_tech,
            cname=dns_info["cname"],
        )

        takeover_risk = detect_takeover_from_cname_and_body(
            cname=dns_info["cname"],
            has_a_record=has_a,
            body=body,
        )

        sec_headers = (http_info or {}).get("security_headers")
        sec_grade = sec_headers.get("grade") if sec_headers else None

        return {
            "subdomain": subdomain,
            "ip_addresses": dns_info["ip_addresses"],
            "cname": dns_info["cname"],
            "cdn_provider": dns_info["cdn_provider"],
            "status": status,
            "http_status_code": status_code,
            "title": title,
            "tech_stack": flat_tech,
            "service_stack": service_stack,
            "tls_info": tls_info,
            "tls_expiry_days": tls_info.get("tls_expiry_days") if tls_info else None,
            "security_headers": sec_headers,
            "security_header_grade": sec_grade,
            "cookie_issues": (http_info or {}).get("cookie_issues", []),
            "exposed_secrets": (http_info or {}).get("exposed_secrets", []),
            "exposed_paths": (http_info or {}).get("exposed_paths", []),
            "takeover_risk": takeover_risk,
            "tags": _auto_tag(subdomain),
        }


async def run_fingerprint(
    subdomains: list[str],
    target: Optional[str] = None,
    run_security_checks: bool = True,
) -> list[dict]:
    """Probe subdomains and update Asset documents with DNS, TLS, HTTP, and stack data."""
    if not subdomains:
        return []

    logger.info("Starting fingerprinting & surface analysis for %d subdomains", len(subdomains))

    httpx_map = await _run_pd_httpx(subdomains)
    sem = asyncio.Semaphore(10)

    tasks = [
        _analyze_single_host(
            sub,
            httpx_map.get(sub.lower()),
            sem,
            run_security_checks=run_security_checks,
        )
        for sub in subdomains
    ]
    analyzed = await asyncio.gather(*tasks)

    assets = assets_collection()
    for item in analyzed:
        sub = item["subdomain"]
        query = {"subdomain": sub, "target": target} if target else {"subdomain": sub}
        tags = item["tags"]

        update_fields = {
            "ip_addresses": item["ip_addresses"],
            "cname": item["cname"],
            "cdn_provider": item["cdn_provider"],
            "status": item["status"],
            "http_status_code": item["http_status_code"],
            "title": item["title"],
            "tech_stack": item["tech_stack"],
            "service_stack": item["service_stack"],
            "tls_info": item["tls_info"],
            "tls_expiry_days": item["tls_expiry_days"],
            "security_headers": item["security_headers"],
            "security_header_grade": item["security_header_grade"],
            "cookie_issues": item["cookie_issues"],
            "exposed_secrets": item["exposed_secrets"],
            "exposed_paths": item["exposed_paths"],
            "takeover_risk": item["takeover_risk"],
        }

        update_doc: dict = {"$set": update_fields}
        if tags:
            update_doc["$addToSet"] = {"tags": {"$each": tags}}

        await assets.update_one(query, update_doc)

    alive_count = sum(1 for a in analyzed if a["status"] == "alive")
    logger.info("Surface analysis complete: %d/%d alive", alive_count, len(analyzed))
    return analyzed
