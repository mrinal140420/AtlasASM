import re

def detect_technologies(headers: dict, body: str = "", url: str = "") -> list[str]:
    tech = set()
    h = {k.lower(): v.lower() for k, v in headers.items()}
    
    # Server header
    server = h.get('server', '')
    if 'nginx' in server: tech.add('Nginx')
    if 'apache' in server: tech.add('Apache')
    if 'iis' in server: tech.add('IIS')
    if 'cloudflare' in server: tech.add('Cloudflare')
    if 'litespeed' in server: tech.add('LiteSpeed')
    
    # X-Powered-By
    xpb = h.get('x-powered-by', '')
    if 'php' in xpb: tech.add('PHP')
    if 'asp.net' in xpb: tech.add('ASP.NET')
    if 'express' in xpb: tech.add('Express')
    if 'next.js' in xpb: tech.add('Next.js')
    
    # Set-Cookie
    cookies = h.get('set-cookie', '')
    if 'phpsessid' in cookies: tech.add('PHP')
    if 'jsessionid' in cookies: tech.add('Java')
    if 'asp.net_sessionid' in cookies: tech.add('ASP.NET')
    if 'wp_settings' in cookies: tech.add('WordPress')
    
    # Body patterns
    body_lower = body.lower()
    if 'content="wordpress' in body_lower or '/wp-content/' in body_lower: tech.add('WordPress')
    if 'react' in body_lower or 'data-reactroot' in body_lower: tech.add('React')
    if 'vue' in body_lower or 'data-v-' in body_lower: tech.add('Vue.js')
    if 'angular' in body_lower or 'ng-app' in body_lower: tech.add('Angular')
    if 'jquery' in body_lower: tech.add('jQuery')
    if 'bootstrap' in body_lower: tech.add('Bootstrap')
    if 'jenkins' in body_lower: tech.add('Jenkins')
    if 'phpmyadmin' in body_lower: tech.add('phpMyAdmin')
    
    return list(tech)
