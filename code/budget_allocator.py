"""Intelligent budget allocation module."""

from collections import defaultdict
from typing import Any, Dict, List, Tuple

from models import AdLimit, CaseScope, MarketingRequest
from performance_analyzer import CandidatePerformance


def allocate_budget(
    req: MarketingRequest,
    scopes: List[CaseScope],
    candidates: List[CandidatePerformance],
    ad_limits: List[AdLimit],
) -> Tuple[List[Dict[str, Any]], float]:
    """Allocate budget to eligible, limit-compliant campaign ads."""
    scope_map = {s.scope_id: s for s in scopes}

    # Build tightest ad_limit per (ad_id, scope_id)
    ad_cap_map: Dict[Tuple[str, str], float] = {}
    for lim in ad_limits:
        if lim.max_spend_usd is not None:
            key = (lim.ad_id, lim.scope_id)
            if key not in ad_cap_map or lim.max_spend_usd < ad_cap_map[key]:
                ad_cap_map[key] = lim.max_spend_usd

    # Filter eligible, confirmed, secondary-compliant campaign candidates
    eligible_cands = []
    for c in candidates:
        scope = scope_map.get(c.scope_id)
        if not scope or scope.eligible != 1:
            continue
        if c.ad_source != "campaign":
            continue
        if c.primary_status != "confirmed" or c.primary_value is None:
            continue
        if c.meets_limit is not True:
            continue
        if req.objective == "net_value" and c.primary_value <= 0:
            continue
        eligible_cands.append(c)

    # Sort by primary objective
    if req.objective == "cost_per_outcome":
        eligible_cands.sort(key=lambda c: (c.primary_value, c.ad_id, c.scope_id))
    else:  # net_value or max_confirmed_outcomes
        eligible_cands.sort(key=lambda c: (-c.primary_value, c.ad_id, c.scope_id))

    remaining = req.budget_usd
    scope_spent: Dict[str, float] = defaultdict(float)
    allocations: List[Dict[str, Any]] = []

    for c in eligible_cands:
        if remaining <= 0:
            break
        scope = scope_map[c.scope_id]
        cap = remaining
        if scope.max_spend_usd is not None:
            cap = min(cap, max(0.0, scope.max_spend_usd - scope_spent[c.scope_id]))
        ad_cap = ad_cap_map.get((c.ad_id, c.scope_id))
        if ad_cap is not None:
            cap = min(cap, ad_cap)

        alloc_amt = round(cap, 2)
        if alloc_amt <= 0:
            continue

        # Use int if whole dollar
        if alloc_amt.is_integer():
            alloc_amt_out: Any = int(alloc_amt)
        else:
            alloc_amt_out = alloc_amt

        allocations.append(
            {
                "ad_variant_id": c.ad_id,
                "scope": {"scope_id": c.scope_id},
                "allocation_usd": alloc_amt_out,
            }
        )
        scope_spent[c.scope_id] += alloc_amt
        remaining = round(remaining - alloc_amt, 2)

    unallocated = round(max(0.0, remaining), 2)
    if unallocated.is_integer():
        unallocated_out: float = float(int(unallocated))
    else:
        unallocated_out = unallocated

    return allocations, unallocated_out
