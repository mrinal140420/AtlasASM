"""Categorized service and technology stack detection."""

from typing import Optional


def detect_stack_categorized(
    headers: dict,
    body: str = "",
    httpx_tech: Optional[list[str]] = None,
    cname: Optional[str] = None,
) -> tuple[list[str], dict[str, list[str]]]:
    """Detect technologies categorized into frontend, backend, server, cdn, and tools.

    Returns:
        Tuple of ``(flat_tech_list, categorized_dict)``.
    """
    frontend: set[str] = set()
    backend: set[str] = set()
    server: set[str] = set()
    cdn: set[str] = set()
    tools: set[str] = set()

    h = {k.lower(): str(v).lower() for k, v in (headers or {}).items()}
    body_lower = (body or "").lower()

    # ── Web Servers & Proxies ───────────────────────────────────────────
    srv = h.get("server", "")
    if "nginx" in srv:
        server.add("Nginx")
    if "apache" in srv:
        server.add("Apache")
    if "iis" in srv or "microsoft-iis" in srv:
        server.add("IIS")
    if "caddy" in srv:
        server.add("Caddy")
    if "litespeed" in srv:
        server.add("LiteSpeed")
    if "gunicorn" in srv:
        server.add("Gunicorn")
        backend.add("Python")
    if "uvicorn" in srv:
        server.add("Uvicorn")
        backend.add("Python")

    # ── CDN / WAF ───────────────────────────────────────────────────────
    if "cloudflare" in srv or "cf-ray" in h:
        cdn.add("Cloudflare")
    if "cloudfront" in srv or "x-amz-cf-id" in h:
        cdn.add("AWS CloudFront")
    if "x-vercel-id" in h or "vercel" in srv:
        cdn.add("Vercel")
    if "x-nf-request-id" in h or "netlify" in srv:
        cdn.add("Netlify")
    if "fastly" in h.get("via", "") or "x-fastly-request-id" in h:
        cdn.add("Fastly")
    if cname:
        cl = cname.lower()
        if "cloudflare" in cl:
            cdn.add("Cloudflare")
        elif "cloudfront" in cl:
            cdn.add("AWS CloudFront")
        elif "fastly" in cl:
            cdn.add("Fastly")
        elif "akamai" in cl:
            cdn.add("Akamai")

    # ── Backend Frameworks & Languages ──────────────────────────────────
    xpb = h.get("x-powered-by", "")
    cookies = h.get("set-cookie", "")

    if "php" in xpb or "phpsessid" in cookies:
        backend.add("PHP")
    if "laravel_session" in cookies or "xsrf-token" in cookies and "laravel" in body_lower:
        backend.add("Laravel")
        backend.add("PHP")
    if "asp.net" in xpb or "x-aspnet-version" in h or "asp.net_sessionid" in cookies:
        backend.add("ASP.NET")
    if "express" in xpb:
        backend.add("Express")
        backend.add("Node.js")
    if "next.js" in xpb or "/_next/static" in body_lower or "__next_data__" in body_lower:
        frontend.add("Next.js")
        backend.add("Node.js")
    if "jsessionid" in cookies:
        backend.add("Java")
    if "csrftoken" in cookies and "django" in body_lower:
        backend.add("Django")
        backend.add("Python")
    if "rails" in xpb or "_rails" in cookies or 'name="csrf-param"' in body_lower:
        backend.add("Ruby on Rails")

    # ── Frontend Frameworks ─────────────────────────────────────────────
    if "react" in body_lower or "data-reactroot" in body_lower or "_reactlistening" in body_lower:
        frontend.add("React")
    if "data-v-" in body_lower or "__vue__" in body_lower or "vue.js" in body_lower:
        frontend.add("Vue.js")
    if "/_nuxt/" in body_lower or "__nuxt__" in body_lower:
        frontend.add("Nuxt.js")
    if "ng-version" in body_lower or "ng-app" in body_lower:
        frontend.add("Angular")
    if "__svelte" in body_lower:
        frontend.add("Svelte")
    if "jquery" in body_lower:
        frontend.add("jQuery")
    if "bootstrap" in body_lower:
        frontend.add("Bootstrap")
    if "tailwindcss" in body_lower:
        frontend.add("Tailwind CSS")

    # ── CMS & DevOps Tools ──────────────────────────────────────────────
    if "wp_settings" in cookies or "/wp-content/" in body_lower or 'content="wordpress' in body_lower:
        tools.add("WordPress")
        backend.add("PHP")
    if "jenkins" in body_lower or "x-jenkins" in h:
        tools.add("Jenkins")
    if "phpmyadmin" in body_lower:
        tools.add("phpMyAdmin")
    if "grafana" in body_lower:
        tools.add("Grafana")
    if "swagger-ui" in body_lower:
        tools.add("Swagger UI")

    # ── Merge pd-httpx detected tech ────────────────────────────────────
    for t in httpx_tech or []:
        tl = t.lower()
        if any(k in tl for k in ("react", "vue", "angular", "next", "nuxt", "svelte", "jquery", "bootstrap", "tailwind")):
            frontend.add(t)
        elif any(k in tl for k in ("php", "python", "django", "flask", "fastapi", "node", "express", "java", "spring", "ruby", "rails", "asp.net", "go", "laravel")):
            backend.add(t)
        elif any(k in tl for k in ("nginx", "apache", "iis", "caddy", "litespeed", "envoy")):
            server.add(t)
        elif any(k in tl for k in ("cloudflare", "cloudfront", "fastly", "akamai", "vercel", "netlify")):
            cdn.add(t)
        else:
            tools.add(t)

    categorized = {
        "frontend": sorted(frontend),
        "backend": sorted(backend),
        "server": sorted(server),
        "cdn": sorted(cdn),
        "tools": sorted(tools),
    }

    flat = sorted(frontend | backend | server | cdn | tools)
    return flat, categorized


def detect_technologies(headers: dict, body: str = "", url: str = "") -> list[str]:
    """Backward-compatible wrapper returning a flat list of detected technologies."""
    flat, _ = detect_stack_categorized(headers=headers, body=body)
    return flat
