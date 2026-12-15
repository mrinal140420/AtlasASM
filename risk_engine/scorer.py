from .rules import RULES


def score_asset(asset: dict) -> tuple[int, list[str]]:
    """Score an asset based on defined rules, contextual multipliers, and triage status."""
    score = 0
    factors: list[str] = []
    finding_status: dict[str, str] = asset.get("finding_status") or {}

    for rule in RULES:
        if rule.check(asset):
            factors.append(rule.name)
            status = finding_status.get(rule.name, "open")
            if status in ("accepted_risk", "false_positive"):
                continue
            score += rule.weight

    # Apply Contextual Multipliers only on active/open factors
    active_factors = {
        f for f in factors if finding_status.get(f, "open") == "open"
    }
    multiplier = 1.0

    if "admin_panel_detected" in active_factors and "no_https" in active_factors:
        multiplier = max(multiplier, 1.5)
        factors.append("context_unencrypted_admin")

    if "exposed_database_port" in active_factors and "dev_staging_asset" in active_factors:
        multiplier = max(multiplier, 1.2)
        factors.append("context_dev_database_exposed")

    if "sensitive_auth_domain" in active_factors and "no_https" in active_factors:
        multiplier = max(multiplier, 1.5)
        factors.append("context_unencrypted_auth")

    if "exposed_secrets_detected" in active_factors and "dev_staging_asset" in active_factors:
        multiplier = max(multiplier, 1.2)
        factors.append("context_dev_secrets_exposed")

    final_score = int(score * multiplier)
    return min(final_score, 100), factors
