from dataclasses import dataclass
from typing import Callable

@dataclass
class Rule:
    name: str
    description: str
    weight: int
    severity: str  # critical, high, medium, low
    check: Callable[[dict], bool]

RULES = [
    # ------------------ DATABASES & BROKERS ------------------
    Rule(
        name="exposed_database_port",
        description="Database port exposed to the internet",
        weight=50,
        severity="critical",
        check=lambda a: any(p in a.get('open_ports', []) for p in [3306, 5432, 27017, 6379, 5984, 9200, 1433, 1521, 33060])
    ),
    Rule(
        name="exposed_message_broker",
        description="Message broker exposed (Kafka, RabbitMQ, etc)",
        weight=40,
        severity="high",
        check=lambda a: any(p in a.get('open_ports', []) for p in [5672, 15672, 9092, 1883, 61613])
    ),

    # ------------------ REMOTE ACCESS & INFRASTRUCTURE ------------------
    Rule(
        name="exposed_rdp_vnc",
        description="Remote Desktop or VNC exposed",
        weight=60,
        severity="critical",
        check=lambda a: any(p in a.get('open_ports', []) for p in [3389, 5900, 5901])
    ),
    Rule(
        name="exposed_telnet_ftp",
        description="Insecure legacy protocol (Telnet/FTP) exposed",
        weight=50,
        severity="critical",
        check=lambda a: any(p in a.get('open_ports', []) for p in [21, 23, 69])
    ),
    Rule(
        name="open_ssh_port",
        description="SSH port is open",
        weight=15,
        severity="medium",
        check=lambda a: 22 in a.get('open_ports', [])
    ),
    Rule(
        name="exposed_docker_api",
        description="Docker or Kubernetes API exposed",
        weight=70,
        severity="critical",
        check=lambda a: any(p in a.get('open_ports', []) for p in [2375, 2376, 6443, 10250])
    ),
    Rule(
        name="exposed_router_admin",
        description="IoT or Router administration port exposed",
        weight=45,
        severity="high",
        check=lambda a: any(p in a.get('open_ports', []) for p in [7547, 8291, 8080, 8443]) and ('routeros' in [t.lower() for t in a.get('tech_stack', [])] or 'mikrotik' in (a.get('title') or '').lower())
    ),

    # ------------------ SENSITIVE SUBDOMAINS ------------------
    Rule(
        name="admin_panel_detected",
        description="Admin panel or portal detected",
        weight=30,
        severity="high",
        check=lambda a: any(kw in a.get('subdomain', '') for kw in ['admin', 'panel', 'manage', 'cp', 'cms', 'portal', 'console', 'root'])
    ),
    Rule(
        name="sensitive_auth_domain",
        description="Authentication, VPN, or SSO portal",
        weight=25,
        severity="high",
        check=lambda a: any(kw in a.get('subdomain', '') for kw in ['vpn', 'auth', 'sso', 'login', 'oauth', 'token'])
    ),
    Rule(
        name="internal_corp_domain",
        description="Internal corporate tools exposed",
        weight=25,
        severity="high",
        check=lambda a: any(kw in a.get('subdomain', '') for kw in ['corp', 'intranet', 'internal', 'jira', 'confluence', 'gitlab'])
    ),
    Rule(
        name="dev_staging_asset",
        description="Development or staging environment",
        weight=20,
        severity="medium",
        check=lambda a: any(a.get('subdomain', '').startswith(kw) for kw in ['dev', 'staging', 'test', 'uat', 'beta', 'qa', 'demo', 'sandbox'])
    ),
    Rule(
        name="backup_storage_domain",
        description="Backup or storage asset exposed",
        weight=30,
        severity="high",
        check=lambda a: any(kw in a.get('subdomain', '') for kw in ['backup', 'storage', 'ftp', 'files', 'archive', 'nas'])
    ),

    # ------------------ WEB VULNERABILITIES & MISCONFIGS ------------------
    Rule(
        name="git_exposed",
        description=".git directory exposed",
        weight=60,
        severity="critical",
        check=lambda a: '.git' in a.get('tech_stack', []) or 'Index of /.git' in (a.get('title') or '')
    ),
    Rule(
        name="env_file_exposed",
        description="Environment file or config exposed",
        weight=70,
        severity="critical",
        check=lambda a: any(kw in (a.get('title') or '').lower() for kw in ['index of /.env', 'docker-compose.yml', 'wp-config'])
    ),
    Rule(
        name="directory_listing_enabled",
        description="Directory listing is enabled",
        weight=35,
        severity="high",
        check=lambda a: 'Index of /' in (a.get('title') or '')
    ),
    Rule(
        name="no_https",
        description="Web application not using HTTPS",
        weight=15,
        severity="low",
        check=lambda a: 80 in a.get('open_ports', []) and 443 not in a.get('open_ports', [])
    ),
    Rule(
        name="non_standard_high_port",
        description="Unusual high port open",
        weight=10,
        severity="low",
        check=lambda a: any(p > 8000 and p not in [8080, 8443, 8888] for p in a.get('open_ports', []))
    ),
    Rule(
        name="swagger_api_exposed",
        description="Swagger / OpenAPI documentation exposed",
        weight=25,
        severity="high",
        check=lambda a: any(kw in (a.get('title') or '').lower() for kw in ['swagger ui', 'openapi', 'api documentation'])
    ),

    # ------------------ SPECIFIC TECHNOLOGIES ------------------
    Rule(
        name="jenkins_ci_detected",
        description="Jenkins CI/CD server exposed",
        weight=40,
        severity="high",
        check=lambda a: 'Jenkins' in a.get('tech_stack', []) or 'Jenkins' in (a.get('title') or '')
    ),
    Rule(
        name="phpmyadmin_detected",
        description="phpMyAdmin administration tool exposed",
        weight=50,
        severity="critical",
        check=lambda a: 'phpMyAdmin' in a.get('tech_stack', []) or 'phpMyAdmin' in (a.get('title') or '')
    ),
    Rule(
        name="apache_tomcat_manager",
        description="Tomcat Web Application Manager exposed",
        weight=40,
        severity="high",
        check=lambda a: 'Tomcat' in a.get('tech_stack', []) and 'Manager' in (a.get('title') or '')
    ),
    Rule(
        name="outdated_nginx",
        description="Outdated Nginx version detected",
        weight=25,
        severity="high",
        check=lambda a: 'Nginx' in a.get('tech_stack', [])
    ),
    Rule(
        name="wordpress_detected",
        description="WordPress CMS exposed",
        weight=15,
        severity="medium",
        check=lambda a: 'WordPress' in a.get('tech_stack', []) or 'wp-admin' in (a.get('title') or '').lower()
    )
]
