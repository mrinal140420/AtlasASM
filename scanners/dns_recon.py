"""DNS resolution, CDN detection, and subdomain takeover checks."""

import logging
from typing import Optional

import dns.asyncresolver
import dns.exception
import dns.resolver

logger = logging.getLogger(__name__)

# CNAME patterns -> CDN/WAF provider
_CDN_CNAME_PATTERNS: dict[str, str] = {
    "cloudflare": "Cloudflare",
    "cdn.cloudflare.net": "Cloudflare",
    "cloudfront.net": "AWS CloudFront",
    "fastly.net": "Fastly",
    "fastlylb.net": "Fastly",
    "akamaiedge.net": "Akamai",
    "akamai.net": "Akamai",
    "edgekey.net": "Akamai",
    "edgesuite.net": "Akamai",
    "azureedge.net": "Azure CDN",
    "azurefd.net": "Azure Front Door",
    "vercel-dns.com": "Vercel",
    "netlify.app": "Netlify",
    "incapdns.net": "Imperva",
    "sucuri.net": "Sucuri",
}

# CNAME suffixes -> (Provider name, HTTP body fingerprints indicating unclaimed resource)
_TAKEOVER_SIGNATURES: dict[str, tuple[str, list[str]]] = {
    "github.io": ("GitHub Pages", ["there isn't a github pages site here", "for root urls (like http://example.com/)"]),
    "herokuapp.com": ("Heroku", ["no such app", "herokucdn.com/error-pages/no-such-app"]),
    "s3.amazonaws.com": ("AWS S3", ["nosuchbucket", "the specified bucket does not exist"]),
    "s3-website": ("AWS S3", ["nosuchbucket", "404 not found"]),
    "azurewebsites.net": ("Azure App Service", ["404 web site not found", "error 404 - web app not found"]),
    "cloudapp.net": ("Azure CloudApp", ["nxdomain"]),
    "pantheonsite.io": ("Pantheon", ["404 error unknown site", "no site detected"]),
    "readthedocs.io": ("ReadTheDocs", ["unknown to read the docs"]),
    "surge.sh": ("Surge.sh", ["project not found"]),
    "ghost.io": ("Ghost", ["the thing you were looking for is no longer here"]),
    "myshopify.com": ("Shopify", ["sorry, this shop is currently unavailable"]),
    "zendesk.com": ("Zendesk", ["help center closed"]),
    "bitbucket.io": ("Bitbucket", ["repository not found"]),
}


def detect_cdn_from_cname(cname: Optional[str]) -> Optional[str]:
    """Identify CDN/WAF provider from a CNAME target."""
    if not cname:
        return None
    lower = cname.lower().rstrip(".")
    for pattern, provider in _CDN_CNAME_PATTERNS.items():
        if pattern in lower:
            return provider
    return None


def detect_takeover_from_cname_and_body(
    cname: Optional[str],
    has_a_record: bool,
    body: str = "",
) -> Optional[dict]:
    """Check whether a CNAME points to an unclaimed third-party service.

    Returns a dict ``{"provider": ..., "cname": ..., "confidence": ...}`` or None.
    """
    if not cname:
        return None

    lower_cname = cname.lower().rstrip(".")
    body_lower = (body or "").lower()

    for suffix, (provider, signatures) in _TAKEOVER_SIGNATURES.items():
        if lower_cname.endswith(suffix) or f".{suffix}" in lower_cname:
            for sig in signatures:
                if sig != "nxdomain" and sig in body_lower:
                    return {
                        "provider": provider,
                        "cname": lower_cname,
                        "confidence": "high",
                        "reason": f"CNAME points to {provider} and response matches unclaimed signature",
                    }
            if not has_a_record:
                return {
                    "provider": provider,
                    "cname": lower_cname,
                    "confidence": "medium",
                    "reason": f"Dangling CNAME to {provider} with no A/AAAA resolution",
                }
    return None


async def resolve_domain_dns(subdomain: str, timeout: float = 4.0) -> dict:
    """Resolve A, AAAA, CNAME, and TXT records for a subdomain."""
    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = timeout
    resolver.timeout = timeout

    ip_addresses: list[str] = []
    cname: Optional[str] = None
    txt_records: list[str] = []

    # CNAME
    try:
        ans = await resolver.resolve(subdomain, "CNAME")
        for rdata in ans:
            cname = str(rdata.target).rstrip(".").lower()
            break
    except (dns.exception.DNSException, Exception):
        pass

    # A & AAAA
    for rtype in ("A", "AAAA"):
        try:
            ans = await resolver.resolve(subdomain, rtype)
            for rdata in ans:
                ip = str(rdata)
                if ip not in ip_addresses:
                    ip_addresses.append(ip)
        except (dns.exception.DNSException, Exception):
            pass

    # TXT
    try:
        ans = await resolver.resolve(subdomain, "TXT")
        for rdata in ans:
            txt_records.append(str(rdata).strip('"'))
    except (dns.exception.DNSException, Exception):
        pass

    cdn_provider = detect_cdn_from_cname(cname)

    return {
        "subdomain": subdomain,
        "ip_addresses": ip_addresses,
        "cname": cname,
        "cdn_provider": cdn_provider,
        "txt_records": txt_records,
    }


async def check_email_security(target: str, timeout: float = 4.0) -> dict:
    """Check SPF and DMARC records for a root domain."""
    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = timeout
    resolver.timeout = timeout

    has_spf = False
    has_dmarc = False

    try:
        ans = await resolver.resolve(target, "TXT")
        for rdata in ans:
            txt = str(rdata).strip('"').lower()
            if txt.startswith("v=spf1"):
                has_spf = True
                break
    except (dns.exception.DNSException, Exception):
        pass

    try:
        ans = await resolver.resolve(f"_dmarc.{target}", "TXT")
        for rdata in ans:
            txt = str(rdata).strip('"').lower()
            if txt.startswith("v=dmarc1"):
                has_dmarc = True
                break
    except (dns.exception.DNSException, Exception):
        pass

    return {"has_spf": has_spf, "has_dmarc": has_dmarc}
