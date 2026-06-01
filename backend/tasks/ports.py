"""
Port scanning task.

Runs nmap as an async subprocess and parses the XML output using
python-libnmap to extract open ports, services, and versions.
"""

import asyncio
import logging
import os
import tempfile

from libnmap.parser import NmapParser

from database.connection import assets_collection

logger = logging.getLogger(__name__)


async def run_portscan(hosts: list[str]) -> dict[str, list[dict]]:
    """Scan hosts for open ports using nmap.

    Runs nmap with service version detection on the top 1000 ports.
    Falls back to TCP connect scan (-sT) if SYN scan fails (requires root).

    Args:
        hosts: List of hostnames or IPs to scan.

    Returns:
        Dictionary mapping each host to a list of port info dicts:
        ``{port: int, service: str, state: str, version: str}``.
    """
    if not hosts:
        return {}

    logger.info("Starting port scan for %d hosts", len(hosts))
    results: dict[str, list[dict]] = {}

    # Write hosts to temp file
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".txt", prefix="atlas_nmap_")
    try:
        with os.fdopen(tmp_fd, "w") as f:
            f.write("\n".join(hosts))

        # Try SYN scan first, fall back to TCP connect scan
        for scan_type in ["-sS", "-sT"]:
            try:
                proc = await asyncio.create_subprocess_exec(
                    "nmap",
                    "-iL", tmp_path,
                    "-sV",          # service version detection
                    scan_type,      # scan type
                    "-T4",          # aggressive timing
                    "--top-ports", "1000",
                    "-oX", "-",     # XML output to stdout
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                try:
                    stdout, stderr = await asyncio.wait_for(
                        proc.communicate(), timeout=300
                    )
                except asyncio.TimeoutError:
                    proc.kill()
                    await proc.wait()
                    logger.warning("nmap timed out after 300s with %s scan", scan_type)
                    continue

                if proc.returncode != 0 and scan_type == "-sS":
                    logger.info(
                        "SYN scan failed (likely needs root), falling back to TCP connect scan"
                    )
                    continue

                if stderr:
                    stderr_text = stderr.decode(errors="replace")
                    if "requires root" in stderr_text.lower() or "permission" in stderr_text.lower():
                        if scan_type == "-sS":
                            logger.info("SYN scan requires root, falling back to -sT")
                            continue
                    logger.debug("nmap stderr: %s", stderr_text[:500])

                # Parse XML output
                xml_output = stdout.decode(errors="replace")
                if not xml_output.strip():
                    logger.warning("nmap produced empty output")
                    break

                try:
                    report = NmapParser.parse(xml_output)
                except Exception as parse_exc:
                    logger.error("Failed to parse nmap XML: %s", parse_exc)
                    break

                for nmap_host in report.hosts:
                    host_addr = nmap_host.address
                    host_ports: list[dict] = []

                    for svc in nmap_host.services:
                        if svc.state == "open":
                            host_ports.append({
                                "port": svc.port,
                                "service": svc.service or "unknown",
                                "state": svc.state,
                                "version": (
                                    f"{svc.service_dict.get('product', '')} "
                                    f"{svc.service_dict.get('version', '')}"
                                ).strip(),
                            })

                    results[host_addr] = host_ports

                    # Also try to match by hostname
                    for hostname in nmap_host.hostnames:
                        results[hostname] = host_ports

                logger.info(
                    "nmap scan complete (%s): %d hosts scanned", scan_type, len(report.hosts)
                )
                break  # Success — don't try fallback

            except FileNotFoundError:
                logger.warning(
                    "nmap binary not found — skipping port scanning. "
                    "Install nmap: https://nmap.org/"
                )
                return results
            except Exception as exc:
                logger.error("nmap error with %s: %s", scan_type, exc, exc_info=True)
                if scan_type == "-sS":
                    continue
                break

    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    # Update Asset documents with port scan results
    assets = assets_collection()
    for host, ports in results.items():
        open_port_numbers = [p["port"] for p in ports]
        services = {str(p["port"]): p["service"] for p in ports}

        await assets.update_one(
            {"$or": [{"subdomain": host}, {"ip_addresses": host}]},
            {
                "$set": {
                    "open_ports": open_port_numbers,
                    "services": services,
                },
            },
        )

    logger.info("Port scan results saved for %d hosts", len(results))
    return results
