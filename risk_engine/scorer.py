from .rules import RULES

def score_asset(asset: dict) -> tuple[int, list[str]]:
    """Score an asset based on defined rules with contextual multipliers."""
    score = 0
    factors = []
    
    for rule in RULES:
        if rule.check(asset):
            score += rule.weight
            factors.append(rule.name)
            
    # Apply Contextual Multipliers
    multiplier = 1.0
    
    # 1. Unencrypted Admin Panel (Extremely High Risk)
    if "admin_panel_detected" in factors and "no_https" in factors:
        multiplier = max(multiplier, 1.5)
        factors.append("context_unencrypted_admin")
        
    # 2. Exposed Database on Dev/Staging (Likely weak/default credentials)
    if "exposed_database_port" in factors and "dev_staging_asset" in factors:
        multiplier = max(multiplier, 1.2)
        factors.append("context_dev_database_exposed")
        
    # 3. Router Admin Panel Unencrypted
    if "exposed_router_admin" in factors and "no_https" in factors:
        multiplier = max(multiplier, 1.3)
        factors.append("context_unencrypted_router")

    # 4. Auth/VPN Domain Unencrypted
    if "sensitive_auth_domain" in factors and "no_https" in factors:
        multiplier = max(multiplier, 1.5)
        factors.append("context_unencrypted_auth")

    # Calculate final score
    final_score = int(score * multiplier)
    
    return min(final_score, 100), factors
