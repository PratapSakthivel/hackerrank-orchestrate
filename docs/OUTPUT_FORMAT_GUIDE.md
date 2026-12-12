# Output Format Guide

`output.csv` uses UTF-8 encoding, LF (`\n`) line endings, and exact header:
`case_id,allocations_json,unallocated_budget_usd,decision_metrics_json,creative_recommendations_json,comparisons_json,evidence_refs_json,rationale`

- Every `*_json` column is a compact single-line JSON array (`[]` when empty).
- `null` is used for pending or unavailable metric values.
- `0` is used for confirmed measured zero.
- `sum(allocation_usd) + unallocated_budget_usd == budget_usd`.
