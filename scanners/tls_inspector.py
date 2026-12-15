"""TLS/SSL certificate inspection for HTTPS hosts."""

import asyncio
import logging
import socket
import ssl
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)


def _inspect_tls_sync(host: str, port: int = 443, timeout: float = 5.0) -> Optional[dict]:
    """Synchronously connect over TLS and extract certificate metadata."""
    ctx = ssl.create_default_context()
    self_signed = False

    def _connect(context: ssl.SSLContext) -> dict:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
                protocol = ssock.version() or ""
                return {"cert": cert or {}, "protocol": protocol}

    verified = True
    try:
        info = _connect(ctx)
    except ssl.SSLCertVerificationError as exc:
        verified = False
        if "self-signed" in str(exc).lower() or "self signed" in str(exc).lower():
            self_signed = True
        # Retry without verification to still read expiry & issuer metadata
        unverified_ctx = ssl.create_default_context()
        unverified_ctx.check_hostname = False
        unverified_ctx.verify_mode = ssl.CERT_NONE
        try:
            info = _connect(unverified_ctx)
        except Exception:
            return {
                "tls_valid": False,
                "tls_self_signed": self_signed,
                "tls_issuer": None,
                "tls_expires_at": None,
                "tls_expiry_days": None,
                "tls_protocol": None,
                "tls_error": str(exc)[:200],
            }
    except Exception:
        return None

    cert = info["cert"]
    protocol = info["protocol"]

    issuer = None
    for rdn in cert.get("issuer", ()):
        for key, val in rdn:
            if key in ("organizationName", "commonName"):
                issuer = val
                break
        if issuer:
            break

    not_after_raw = cert.get("notAfter")
    expires_at_iso = None
    expiry_days: Optional[int] = None
    if not_after_raw:
        try:
            dt = datetime.strptime(not_after_raw, "%b %d %H:%M:%S %Y %Z").replace(
                tzinfo=timezone.utc
            )
            expires_at_iso = dt.isoformat()
            expiry_days = (dt - datetime.now(timezone.utc)).days
        except ValueError:
            pass

    return {
        "tls_valid": verified and (expiry_days is None or expiry_days >= 0),
        "tls_self_signed": self_signed,
        "tls_issuer": issuer,
        "tls_expires_at": expires_at_iso,
        "tls_expiry_days": expiry_days,
        "tls_protocol": protocol,
        "tls_error": None,
    }


async def inspect_tls(host: str, port: int = 443, timeout: float = 5.0) -> Optional[dict]:
    """Asynchronously inspect TLS certificate for a host."""
    try:
        return await asyncio.to_thread(_inspect_tls_sync, host, port, timeout)
    except Exception as exc:
        logger.debug("TLS inspection failed for %s: %s", host, exc)
        return None
