"""Adapter of ContentForge quote validity and inventory provenance."""
from types import SimpleNamespace
from stretch.native_cf.content_api.data_layer.w7_quote import require_window, QuoteBlocked
from stretch.native_cf.content_api.inventory_provenance import provenance_error

def lookup(policies, day):
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "missing target date"}
    eligible = []
    for policy in policies:
        # Native provenance guard rejects authority claims in client forms.
        if provenance_error(SimpleNamespace(is_simulated=True), policy.get("form", {})):
            continue
        if policy.get("source") != "policy_db":
            continue
        try:
            require_window(policy, day)
        except QuoteBlocked:
            continue
        eligible.append(policy)
    if not eligible:
        return {"policy_id": None, "abstain": True, "reason": "no valid policy"}
    p = max(eligible, key=lambda row: (row["valid_from"], row["policy_id"]))
    return {"policy_id": p["policy_id"], "source": p["source"],
            "valid_from": p["valid_from"], "valid_to": p["valid_to"], "abstain": False}
