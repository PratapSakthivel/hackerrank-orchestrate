# Decision Engine

## Budget Allocation Logic (`code/budget_allocator.py`)

1. **Eligibility Filtering**: A candidate `(ad_id, scope_id)` is eligible only if:
   - `case_scopes.eligible == 1`
   - `ads.ad_source == "campaign"` (peer ads are never funded)
   - `primary_status == "confirmed"` and `primary_value is not None`
   - `meets_limit is True` (confirmed secondary metric satisfies `<=` or `>=` `secondary_limit_pct`)
   - For `net_value` objective, `primary_value > 0`
2. **Ranking**:
   - `cost_per_outcome`: ascending `primary_value` (cheapest per outcome first)
   - `net_value`: descending `primary_value` (highest net value first)
   - `max_confirmed_outcomes`: descending `primary_value` (most outcomes first)
3. **Greedy Allocation**:
   - Allocates up to `min(remaining_budget, scope.max_spend_usd - scope_spent, ad_limit.max_spend_usd)`.
   - Any remaining budget that cannot be safely allocated is recorded in `unallocated_budget_usd`.
