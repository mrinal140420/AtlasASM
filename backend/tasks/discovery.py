"""
Subdomain discovery task.

Combines subfinder subprocess output with crt.sh certificate transparency
logs to produce a comprehensive subdomain list for a target domain.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone

import httpx

from database.connection import assets_collection

logger = logging.getLogger(__name__)


async def _run_subfinder(target: str, timeout: int = 120) -> list[str]:
    """Run subfinder as an async subprocess.

    Args:
        target: Root domain to enumerate subdomains for.
        timeout: Maximum seconds to wait for subfinder.

    Returns:
        Deduplicated list of discovered subdomains.
    """
    subdomains: list[str] = []
    try:
        proc = await asyncio.create_subprocess_exec(
            "subfinder", "-d", target, "-json", "-silent",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            logger.warning("subfinder timed out after %ds for target=%s", timeout, target)
            return subdomains

        if stderr:
            logger.debug("subfinder stderr: %s", stderr.decode(errors="replace")[:500])

        for line in stdout.decode(errors="replace").strip().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                host = data.get("host", "").strip().lower()
                if host:
                    subdomains.append(host)
            except json.JSONDecodeError:
                # Fallback: treat raw line as a subdomain
                cleaned = line.strip().lower()
                if cleaned and "." in cleaned:
                    subdomains.append(cleaned)

    except FileNotFoundError:
        logger.warning(
            "subfinder binary not found — skipping subprocess discovery. "
            "Install from https://github.com/projectdiscovery/subfinder"
        )
    except Exception as exc:
        logger.error("subfinder error: %s", exc, exc_info=True)

    return subdomains


async def _query_crtsh(target: str) -> list[str]:
    """Query crt.sh certificate transparency logs.

    Args:
        target: Root domain to search certificates for.

    Returns:
        Deduplicated list of subdomains found in CT logs.
    """
    subdomains: list[str] = []
    url = f"https://crt.sh/?q=%25.{target}&output=json"

    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            entries = resp.json()

        for entry in entries:
            for field in ("common_name", "name_value"):
                value = entry.get(field, "")
                # name_value can contain multiple newline-separated entries
                for name in value.split("\n"):
                    name = name.strip().lower().lstrip("*.")
                    if name and name.endswith(f".{target}") or name == target:
                        subdomains.append(name)

    except httpx.TimeoutException:
        logger.warning("crt.sh request timed out for target=%s", target)
    except Exception as exc:
        logger.error("crt.sh query error: %s", exc, exc_info=True)

    return subdomains


async def run_discovery(target: str) -> list[str]:
    """Execute full subdomain discovery pipeline.

    Runs subfinder and crt.sh concurrently, merges and deduplicates results,
    and upserts each subdomain as an Asset document in MongoDB.

    Args:
        target: Root domain to discover subdomains for.

    Returns:
        Sorted, deduplicated list of all discovered subdomains.
    """
    logger.info("Starting discovery for target=%s", target)

    # Run both sources concurrently
    subfinder_results, crtsh_results = await asyncio.gather(
        _run_subfinder(target),
        _query_crtsh(target),
    )

    # Merge and deduplicate
    all_subdomains = sorted(set(subfinder_results + crtsh_results))
    logger.info(
        "Discovery for %s: subfinder=%d, crt.sh=%d, merged=%d",
        target,
        len(subfinder_results),
        len(crtsh_results),
        len(all_subdomains),
    )

    if not all_subdomains:
        logger.warning("No subdomains discovered for target=%s", target)
        return []

    # Upsert each subdomain as an Asset document
    assets = assets_collection()
    now = datetime.now(timezone.utc)

    for subdomain in all_subdomains:
        await assets.update_one(
            {"subdomain": subdomain, "target": target},
            {
                "$set": {
                    "last_seen": now,
                    "target": target,
                    "subdomain": subdomain,
                },
                "$setOnInsert": {
                    "ip_addresses": [],
                    "cname": None,
                    "cdn_provider": None,
                    "status": "unknown",
                    "http_status_code": None,
                    "title": None,
                    "tech_stack": [],
                    "service_stack": {},
                    "open_ports": [],
                    "services": {},
                    "tls_info": None,
                    "tls_expiry_days": None,
                    "security_headers": None,
                    "security_header_grade": None,
                    "cookie_issues": [],
                    "exposed_secrets": [],
                    "exposed_paths": [],
                    "takeover_risk": None,
                    "finding_status": {},
                    "risk_score": 0,
                    "risk_factors": [],
                    "first_seen": now,
                    "tags": [],
                },
            },
            upsert=True,
        )

    logger.info("Upserted %d assets for target=%s", len(all_subdomains), target)
    return all_subdomains
