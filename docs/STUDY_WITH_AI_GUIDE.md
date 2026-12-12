# Complete Project Study Guide (Paste into ChatGPT / Claude)

Copy and paste this entire file into ChatGPT or Claude and say:
**"Explain this project to me step-by-step and quiz me on it for my HackerRank AI interview."**

---

## 1. What Problem Does This Project Solve?
For the **HackerRank Orchestrate December 2026** challenge, I built an autonomous **Marketing Campaign Budget-Allocation Agent** in Python.
- **Input**: 500 marketing requests (`dataset/marketing_requests.csv`) across 30 client campaigns, plus 8 SQLite databases (`ads.sqlite`, `case_scopes.sqlite`, `delivery_report.sqlite`, `outcome_reports.sqlite`, `secondary_reports.sqlite`, `ad_limits.sqlite`, `ab_tests.sqlite`, `video_segment_metrics.sqlite`).
- **Goal**: Decide which ads to fund, in which scopes, and how much USD to allocate—while maximizing the client's primary objective (`cost_per_outcome`, `net_value`, or `max_confirmed_outcomes`), protecting their secondary metric limit (e.g., `seven_day_uninstall_rate <= 10%`), respecting the `as_of` cutoff date, and citing every claim with real database IDs.
- **Output**: `output.csv` with 500 rows, validated by an automated evaluator (`500/500 PASSED`).

## 2. How the Pipeline Works (Step-by-Step)
1. **Load Requests (`code/data_access.py`)**: Reads `MarketingRequest` rows from CSV.
2. **Cutoff-Aware SQLite Queries (`DataStore`)**: Queries all 8 SQLite databases in read-only mode (`mode=ro`), filtering `delivery_date <= as_of`, `reported_on <= as_of`, and `effective_on <= as_of` to prevent future data leakage.
3. **Performance Analysis (`code/performance_analyzer.py`)**:
   - Groups deliveries by `(ad_id, scope_id)`.
   - Computes primary metric (`cost_per_outcome`, `net_value`, `max_confirmed_outcomes`) and secondary rate (`numerator / denominator * 100`).
   - Marks each metric as `confirmed`, `pending`, or `unavailable`, and sets `meets_limit` (`True`, `False`, or `None`).
4. **Creative & A/B Analysis (`code/creative_analyzer.py`, `code/ab_test_analyzer.py`)**:
   - Finds high-engagement video segments (`MM:SS–MM:SS`) from `video_segment_metrics.sqlite`.
   - Summarizes completed A/B tests from `ab_tests.sqlite` and proposes follow-up tests.
5. **Budget Allocation (`code/budget_allocator.py`)**:
   - Filters to `eligible == 1` scopes, `ad_source == 'campaign'` (never funds `peer` ads), `primary_status == 'confirmed'`, and `meets_limit is True`.
   - Ranks by primary objective and allocates greedily within `case_scopes.max_spend_usd` and `ad_limits.max_spend_usd`.
   - Leaves unsupported budget in `unallocated_budget_usd` so `sum(allocations) + unallocated == budget_usd`.
6. **Output & Evaluation (`code/output_writer.py`, `code/evaluation/main.py`)**:
   - Writes UTF-8, LF-line-ending `output.csv` with compact JSON.
   - Evaluator checks all 500 rows and writes `evaluation.md` (500/500 PASS) and `usage_report.md`.
