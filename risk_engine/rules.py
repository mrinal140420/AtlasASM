from dataclasses import dataclass
from typing import Callable


@dataclass
class Rule:
    name: str
    description: str
    weight: int
    severity: str  # critical, high, medium, low
    remediation: str
    check: Callable[[dict], bool]


def _has_exposed_path(asset: dict, finding_key: str) -> bool:
    return any(p.get("finding") == finding_key for p in asset.get("exposed_paths", []))


RULES = [
    # ------------------ HIGH-SIGNAL SaaS / WEB EXPOSURES ------------------
    Rule(
        name="exposed_secrets_detected",
        description="Exposed API key, token, or private key detected in public response",
        weight=85,
        severity="critical",
        remediation="Revoke and rotate the exposed credential immediately and remove it from client-side bundles or public config files.",
        check=lambda a: len(a.get("exposed_secrets", [])) > 0,
    ),
    Rule(
        name="subdomain_takeover_risk",
        description="Dangling CNAME points to an unclaimed third-party service (Subdomain Takeover)",
        weight=80,
        severity="critical",
        remediation="Remove the dangling DNS CNAME record or claim the target resource on the third-party provider.",
        check=lambda a: bool(a.get("takeover_risk")),
    ),
    Rule(
        name="git_exposed",
        description=".git directory or HEAD file exposed",
        weight=65,
        severity="critical",
        remediation="Block access to /.git* at the web server or reverse proxy and rotate any secrets that were in repository history.",
        check=lambda a: (
            _has_exposed_path(a, "git_exposed")
            or ".git" in a.get("tech_stack", [])
            or "Index of /.git" in (a.get("title") or "")
        ),
    ),
    Rule(
        name="env_file_exposed",
        description="Environment file (.env) or configuration exposed",
        weight=75,
        severity="critical",
        remediation="Deny public access to .env and config files immediately and rotate all exposed database/API credentials.",
        check=lambda a: (
            _has_exposed_path(a, "env_file_exposed")
            or any(
                kw in (a.get("title") or "").lower()
                for kw in ["index of /.env", "docker-compose.yml", "wp-config"]
            )
        ),
    ),
    Rule(
        name="swagger_api_exposed",
        description="Swagger / OpenAPI documentation exposed publicly",
        weight=25,
        severity="high",
        remediation="Restrict API documentation endpoints to authenticated users or internal networks if not meant to be public.",
        check=lambda a: (
            _has_exposed_path(a, "swagger_api_exposed")
            or any(
                kw in (a.get("title") or "").lower()
                for kw in ["swagger ui", "openapi", "api documentation"]
            )
        ),
    ),
    Rule(
        name="actuator_exposed",
        description="Spring Boot Actuator endpoint exposed",
        weight=35,
        severity="high",
        remediation="Disable or restrict /actuator/* endpoints behind authentication or an internal management port.",
        check=lambda a: _has_exposed_path(a, "actuator_exposed"),
    ),
    Rule(
        name="directory_listing_enabled",
        description="Directory listing is enabled",
        weight=35,
        severity="high",
        remediation="Disable autoindex / directory listing in Nginx, Apache, or object storage configuration.",
        check=lambda a: "Index of /" in (a.get("title") or ""),
    ),

    # ------------------ TLS & TRANSPORT SECURITY ------------------
    Rule(
        name="tls_expired_or_invalid",
        description="TLS certificate is expired, invalid, or self-signed",
        weight=45,
        severity="high",
        remediation="Renew or replace the TLS certificate with a valid CA-signed certificate (e.g. Let's Encrypt).",
        check=lambda a: (
            (a.get("tls_expiry_days") is not None and a["tls_expiry_days"] < 0)
            or bool((a.get("tls_info") or {}).get("tls_self_signed"))
            or ((a.get("tls_info") or {}).get("tls_valid") is False)
        ),
    ),
    Rule(
        name="tls_expiring_soon",
        description="TLS certificate expires within 14 days",
        weight=20,
        severity="medium",
        remediation="Ensure automated certificate renewal (certbot/ACME) is functioning before expiration.",
        check=lambda a: (
            a.get("tls_expiry_days") is not None and 0 <= a["tls_expiry_days"] <= 14
        ),
    ),
    Rule(
        name="no_https",
        description="Web application is not serving HTTPS",
        weight=20,
        severity="medium",
        remediation="Enable HTTPS with TLS 1.2+ and redirect all HTTP traffic to HTTPS.",
        check=lambda a: (
            a.get("status") == "alive"
            and a.get("tls_info") is None
            and 443 not in a.get("open_ports", [])
            and (a.get("http_status_code") is not None or 80 in a.get("open_ports", []))
        ),
    ),

    # ------------------ HTTP HEADERS & COOKIE SECURITY ------------------
    Rule(
        name="weak_security_headers",
        description="Critical HTTP security headers missing (Grade D or F)",
        weight=15,
        severity="medium",
        remediation="Configure HSTS, Content-Security-Policy, X-Frame-Options, X-Content-Type-Options, and Referrer-Policy.",
        check=lambda a: (
            a.get("status") == "alive"
            and a.get("security_header_grade") in ("D", "F")
        ),
    ),
    Rule(
        name="insecure_cookies",
        description="Cookies set without HttpOnly, Secure, or SameSite flags",
        weight=15,
        severity="medium",
        remediation="Set HttpOnly, Secure, and SameSite=Lax/Strict attributes on all session and auth cookies.",
        check=lambda a: len(a.get("cookie_issues", [])) > 0,
    ),

    # ------------------ SENSITIVE SUBDOMAINS ------------------
    Rule(
        name="admin_panel_detected",
        description="Admin panel or portal detected",
        weight=30,
        severity="high",
        remediation="Place administrative interfaces behind VPN/Zero-Trust access or enforce MFA and IP allowlisting.",
        check=lambda a: any(
            kw in a.get("subdomain", "")
            for kw in ["admin", "panel", "manage", "cp", "cms", "portal", "console", "root"]
        ),
    ),
    Rule(
        name="sensitive_auth_domain",
        description="Authentication, VPN, or SSO portal",
        weight=25,
        severity="high",
        remediation="Enforce HTTPS, HSTS, MFA, and brute-force rate limiting on authentication portals.",
        check=lambda a: any(
            kw in a.get("subdomain", "")
            for kw in ["vpn", "auth", "sso", "login", "oauth", "token"]
        ),
    ),
    Rule(
        name="internal_corp_domain",
        description="Internal corporate tools exposed",
        weight=25,
        severity="high",
        remediation="Restrict internal collaboration/CI tools to corporate VPN or SSO.",
        check=lambda a: any(
            kw in a.get("subdomain", "")
            for kw in ["corp", "intranet", "internal", "jira", "confluence", "gitlab"]
        ),
    ),
    Rule(
        name="dev_staging_asset",
        description="Development or staging environment exposed",
        weight=20,
        severity="medium",
        remediation="Restrict dev/staging environments from public internet access and disable debug modes.",
        check=lambda a: any(
            a.get("subdomain", "").startswith(kw)
            for kw in ["dev", "staging", "test", "uat", "beta", "qa", "demo", "sandbox"]
        ),
    ),
    Rule(
        name="backup_storage_domain",
        description="Backup or storage asset exposed",
        weight=30,
        severity="high",
        remediation="Verify bucket/storage permissions and disable public directory listing.",
        check=lambda a: any(
            kw in a.get("subdomain", "")
            for kw in ["backup", "storage", "ftp", "files", "archive", "nas"]
        ),
    ),

    # ------------------ SPECIFIC TECHNOLOGIES & LEGACY PORTS ------------------
    Rule(
        name="jenkins_ci_detected",
        description="Jenkins CI/CD server exposed",
        weight=40,
        severity="high",
        remediation="Restrict Jenkins to internal networks/VPN and disable anonymous read access.",
        check=lambda a: "Jenkins" in a.get("tech_stack", []) or "Jenkins" in (a.get("title") or ""),
    ),
    Rule(
        name="phpmyadmin_detected",
        description="phpMyAdmin administration tool exposed",
        weight=50,
        severity="critical",
        remediation="Remove phpMyAdmin from public exposure or restrict via SSH tunnel/VPN.",
        check=lambda a: "phpMyAdmin" in a.get("tech_stack", []) or "phpMyAdmin" in (a.get("title") or ""),
    ),
    Rule(
        name="apache_tomcat_manager",
        description="Tomcat Web Application Manager exposed",
        weight=40,
        severity="high",
        remediation="Restrict Tomcat Manager to localhost/VPN and remove default credentials.",
        check=lambda a: "Tomcat" in a.get("tech_stack", []) and "Manager" in (a.get("title") or ""),
    ),
    Rule(
        name="wordpress_detected",
        description="WordPress CMS exposed",
        weight=10,
        severity="low",
        remediation="Keep WordPress core and plugins updated, disable XML-RPC if unused, and protect /wp-admin.",
        check=lambda a: "WordPress" in a.get("tech_stack", []) or "wp-admin" in (a.get("title") or "").lower(),
    ),
    Rule(
        name="exposed_database_port",
        description="Database port exposed to the internet",
        weight=50,
        severity="critical",
        remediation="Bind database services to private interfaces/VPC and block external access via firewall.",
        check=lambda a: any(
            p in a.get("open_ports", [])
            for p in [3306, 5432, 27017, 6379, 5984, 9200, 1433, 1521, 33060]
        ),
    ),
    Rule(
        name="exposed_rdp_vnc",
        description="Remote Desktop or VNC exposed",
        weight=60,
        severity="critical",
        remediation="Disable public RDP/VNC access and require VPN + NLA/MFA.",
        check=lambda a: any(p in a.get("open_ports", []) for p in [3389, 5900, 5901]),
    ),
]

RULES_BY_NAME: dict[str, Rule] = {r.name: r for r in RULES}
