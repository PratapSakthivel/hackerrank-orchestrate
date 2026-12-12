# Interview Preparation Guide

## 1. 2-Minute Project Introduction
"I built an evidence-grounded marketing budget-allocation agent in Python for the HackerRank Orchestrate December 2026 challenge. The agent processes 500 marketing requests across 30 client campaigns. For each request, it queries 8 SQLite databases—respecting the request's `as_of` cutoff date so no future data leaks in—calculates primary objectives like cost per outcome or net value, checks secondary metric limits like uninstall or return rates, analyzes completed A/B tests and video segment engagement, and allocates budget only to eligible, limit-compliant ads while leaving unsupported budget unallocated. Every decision is backed by explicit `source_id` citations, and the entire 500-case run is validated by an automated evaluator with 500/500 passing."

## 2. 5-Minute Technical Explanation
Walk through: (1) Input parsing from `dataset/marketing_requests.csv`, (2) `DataStore` in `code/data_access.py` querying 8 SQLite DBs with `reported_on <= as_of` and `delivery_date <= as_of`, (3) `performance_analyzer.py` distinguishing `confirmed`, `pending`, and `unavailable` metrics, (4) `creative_analyzer.py` and `ab_test_analyzer.py`, (5) `budget_allocator.py` enforcing `eligible == 1`, `ad_source == 'campaign'`, `meets_limit is True`, and scope/ad spend caps, and (6) `evaluation/main.py` verifying all 500 rows.

## 3. Architecture & Design Choices
- **Why Python**: Native `sqlite3`, `csv`, `json`, `dataclasses`, and `unittest` in the standard library allow zero-dependency, deterministic execution.
- **Why Deterministic Pipeline**: Ensures 100% reproducibility, zero hallucinated `source_id`s, exact arithmetic, $0.00 API cost, and 3.87s runtime for 500 cases.
- **As-of Cutoff**: Every SQL query filters `delivery_date <= as_of` and `reported_on <= as_of` to prevent data leakage.
- **Future Improvements**: Multimodal image/video frame inspection for `dataset/media/` and optional LLM-assisted natural-language rationale polishing.

---

## 30 Technical Interview Questions & Answers

1. **Q: What problem does your agent solve?**
   A: It decides how to split a client's remaining marketing budget across eligible ad variants and scopes based on historical performance, secondary metric limits, and `as_of` cutoffs.
2. **Q: Why didn't you fund the ad with the highest CTR?**
   A: High clicks don't guarantee qualifying outcomes or secondary limit compliance (e.g., an ad might have high CTR but fail the uninstall or return rate limit).
3. **Q: How do you prevent future data leakage?**
   A: Every SQLite query in `data_access.py` filters `delivery_date <= as_of`, `reported_on <= as_of`, and `effective_on <= as_of`.
4. **Q: What happens when a secondary metric is `pending`?**
   A: `meets_limit` is set to `None` (`null` in JSON), and `budget_allocator.py` excludes that candidate from receiving rollout budget.
5. **Q: How do you distinguish `0` from `null` in `output.csv`?**
   A: Confirmed zero counts are serialized as numeric `0`, while pending or unavailable metrics are serialized as JSON `null`.
6. **Q: How does `budget_allocator.py` handle multiple caps?**
   A: It takes `min(remaining_budget, scope.max_spend_usd - scope_spent, ad_limit.max_spend_usd)`.
7. **Q: Why might budget remain unallocated?**
   A: When all eligible, compliant ads hit their scope/ad caps, or when no candidate has confirmed, limit-compliant performance.
8. **Q: How are peer ads (`ad_source = 'peer'`) handled?**
   A: They are never funded in `allocations_json` (`ad_source != "campaign"` is filtered out).
9. **Q: How do you compute `cost_per_outcome`?**
   A: `spend_usd / total_outcomes` when `total_outcomes > 0` and `status == 'confirmed'`.
10. **Q: How do you compute `net_value`?**
    A: `total_outcomes * (outcome_value_usd - incentive_cost_usd) - spend_usd`.
11. **Q: How are secondary metrics evaluated?**
    A: `(sum(numerator) / sum(denominator)) * 100`, compared against `secondary_limit_pct` using `<=` or `>=`.
12. **Q: How does `creative_analyzer.py` use video data?**
    A: It inspects `video_segment_metrics.sqlite` for segments with `segment_start_ms > 0` and `cta_clicks > 0` and formats `MM:SS–MM:SS` timestamps.
13. **Q: How does `ab_test_analyzer.py` handle completed tests?**
    A: It groups `ab_tests.sqlite` by `comparison_id` and `arm_id`, aggregates arm spend, outcomes, and secondary rates, and reports `status: "analyzed"`.
14. **Q: When do you propose a new A/B test?**
    A: When `creative_recs` identifies a testable element (like a video opening), proposing `status: "proposed"` with `varied`, `held_fixed`, and `decision_rule`.
15. **Q: How do you ensure `output.csv` is valid?**
    A: `output_writer.py` uses UTF-8, LF line endings, `csv.writer`, and `json.dumps(..., separators=(",", ":"))`.
16. **Q: What does `code/evaluation/main.py` check?**
    A: Header match, 500 unique `case_id`s, valid JSON arrays, budget reconciliation, scope eligibility, campaign-only ads, secondary limits, and non-empty `evidence_refs_json`.
17. **Q: Why use SQLite `mode=ro` URI?**
    A: It guarantees the agent never accidentally mutates the supplied dataset databases.
18. **Q: How fast is the full 500-case run?**
    A: ~3.87 seconds for all 500 requests (4,000 SQLite queries).
19. **Q: What is the difference between `sample_marketing_requests.csv` and `marketing_requests.csv`?**
    A: `sample_marketing_requests.csv` has 37 worked examples with `sample_output.csv`; `marketing_requests.csv` has the 500 scored requests.
20. **Q: How do you handle `outcome_reports` with multiple rows per delivery?**
    A: `_latest_by_delivery` keeps the latest `reported_on <= as_of` per `delivery_id`.
21. **Q: What if `denominator` is 0 in `secondary_reports`?**
    A: The secondary metric status is marked `unavailable` and `meets_limit` is `None`.
22. **Q: How are `evidence_refs_json` populated?**
    A: Every allocation, metric, ad limit, A/B test, and video segment cites its actual `case_id`, `report_id`, `limit_id`, `comparison_id`, or `segment_report_id`.
23. **Q: Why use `dataclasses` in `models.py`?**
    A: They provide clean type hints, readable attribute access, and easy construction from `sqlite3.Row` dicts.
24. **Q: How do you test edge cases?**
    A: `code/tests/test_agent.py` tests zero budget, pending secondary metrics, peer/ineligible exclusion, ad limits, and `case_01` integration.
25. **Q: What is `unallocated_budget_usd`?**
    A: `budget_usd - sum(allocation_usd)` from rollout allocations, reconciled to 2 decimal places.
26. **Q: Can a proposed test's cost be subtracted from `unallocated_budget_usd`?**
    A: No, per `problem_statement.md`, `unallocated_budget_usd` is calculated from rollout allocations alone.
27. **Q: How did you structure `code.zip`?**
    A: Staged in a clean directory excluding `dataset/`, `.git/`, `__pycache__/`, and `.env`, containing `code/`, `evaluation/`, `README.md`, and `requirements.txt`.
28. **Q: What is in `chat_transcript.zip`?**
    A: `log.txt` and `agent-trace.zip` at the root of the archive.
29. **Q: How did you keep secrets out of the repo and traces?**
    A: Never stored API keys in code or `.env`, redacted secrets from `log.txt`, and inspected traces before packaging.
30. **Q: What would you add in v2?**
    A: Multimodal inspection of `dataset/media/` images/videos and automated `campaign_briefs/` Markdown parsing.
