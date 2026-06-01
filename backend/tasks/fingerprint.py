"""
HTTP fingerprinting task.

Uses ProjectDiscovery httpx (pd-httpx) to probe alive hosts and extract
HTTP status codes, page titles, and detected technologies. Also applies
custom auto-tagging based on subdomain naming patterns.
"""

import asyncio
import json
import logging
import tempfile
import os
from typing import Optional

from database.connection import assets_collection

logger = logging.getLogger(__name__)

# Subdomain patterns for auto-tagging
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
    """Generate tags based on subdomain naming patterns.

    Args:
        subdomain: The fully qualified subdomain.

    Returns:
        List of matched tag strings.
    """
    tags: list[str] = []
    parts = subdomain.lower().replace(".", " ").replace("-", " ").split()
    for tag, patterns in _TAG_PATTERNS.items():
        for pattern in patterns:
            if pattern in parts:
                tags.append(tag)
                break
    return tags


async def run_fingerprint(subdomains: list[str]) -> list[dict]:
    """Probe subdomains with pd-httpx and update Asset documents.

    Args:
        subdomains: List of subdomains to probe.

    Returns:
        List of result dictionaries with host, status_code, title, tech.
    """
    if not subdomains:
        return []

    logger.info("Starting fingerprinting for %d subdomains", len(subdomains))
    results: list[dict] = []

    # Write subdomains to a temp file
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".txt", prefix="atlas_httpx_")
    try:
        with os.fdopen(tmp_fd, "w") as f:
            f.write("\n".join(subdomains))

        # Run pd-httpx subprocess
        try:
            proc = await asyncio.create_subprocess_exec(
                "pd-httpx",
                "-l", tmp_path,
                "-json", "-silent",
                "-sc",       # status code
                "-title",    # page title
                "-td",       # tech detect
                "-fr",       # follow redirects
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=180)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                logger.warning("pd-httpx timed out after 180s")
                return results

            if stderr:
                logger.debug("pd-httpx stderr: %s", stderr.decode(errors="replace")[:500])

            for line in stdout.decode(errors="replace").strip().splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    result = {
                        "host": data.get("input", data.get("host", "")),
                        "status_code": data.get("status_code", data.get("status-code")),
                        "title": data.get("title", ""),
                        "tech": data.get("tech", data.get("technologies", [])),
                        "final_url": data.get("url", data.get("final_url", "")),
                    }
                    # Normalize tech to a list
                    if isinstance(result["tech"], str):
                        result["tech"] = [result["tech"]] if result["tech"] else []
                    results.append(result)
                except json.JSONDecodeError:
                    logger.debug("Skipping non-JSON pd-httpx line: %s", line[:100])

        except FileNotFoundError:
            logger.warning(
                "pd-httpx binary not found — skipping HTTP fingerprinting. "
                "Install from https://github.com/projectdiscovery/httpx"
            )
            return results
        except Exception as exc:
            logger.error("pd-httpx error: %s", exc, exc_info=True)
            return results

    finally:
        # Clean up temp file
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    # Update Asset documents with fingerprint results
    assets = assets_collection()
    host_result_map: dict[str, dict] = {}
    for r in results:
        host = r["host"].lower().strip()
        host_result_map[host] = r

    for subdomain in subdomains:
        result = host_result_map.get(subdomain.lower())
        tags = _auto_tag(subdomain)

        if result:
            status_code = result.get("status_code")
            status = "alive" if status_code and 100 <= status_code < 600 else "dead"
            tech = result.get("tech", [])
            title = result.get("title", "")

            update: dict = {
                "$set": {
                    "status": status,
                    "http_status_code": status_code,
                    "title": title if title else None,
                    "tech_stack": tech,
                },
                "$addToSet": {"tags": {"$each": tags}} if tags else {},
            }
            # Remove empty $addToSet if no tags
            if not tags:
                update.pop("$addToSet", None)

            await assets.update_one(
                {"subdomain": subdomain},
                update,
            )
        else:
            # No response — mark as dead
            update_doc: dict = {"$set": {"status": "dead"}}
            if tags:
                update_doc["$addToSet"] = {"tags": {"$each": tags}}
            await assets.update_one(
                {"subdomain": subdomain},
                update_doc,
            )

    logger.info(
        "Fingerprinting complete: %d/%d hosts responded",
        len(results),
        len(subdomains),
    )
    return results
