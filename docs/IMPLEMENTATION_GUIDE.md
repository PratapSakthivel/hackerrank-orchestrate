# Implementation Guide

| Module | Responsibility | Input | Output |
| --- | --- | --- | --- |
| `code/config.py` | Paths & constants | File system layout | `DB_PATHS`, `OUTPUT_COLUMNS` |
| `code/models.py` | Typed dataclasses | Raw dict/row data | `MarketingRequest`, `CasePlan`, etc. |
| `code/data_access.py` | Cutoff-aware SQLite & CSV queries | `case_id`, `scope_ids`, `as_of` | Typed record lists |
| `code/performance_analyzer.py` | Primary & secondary metric calculation | Deliveries, outcome & secondary reports | `List[CandidatePerformance]` |
| `code/creative_analyzer.py` | Video segment engagement analysis | Ads, deliveries, video segments | `creative_recommendations_json` |
| `code/ab_test_analyzer.py` | Completed A/B test & proposed test logic | `ab_tests`, deliveries, reports | `comparisons_json` |
| `code/budget_allocator.py` | Greedy constrained budget allocation | Candidates, scopes, ad limits | `allocations_json`, `unallocated_budget_usd` |
| `code/agent.py` | End-to-end request orchestration | `MarketingRequest` | `CasePlan` |
| `code/output_writer.py` | UTF-8 LF CSV serialization | `List[CasePlan]` | `output.csv` |
| `code/evaluation/main.py` | Full-run validation & reporting | `output.csv`, `marketing_requests.csv` | `evaluation.md`, `usage_report.md` |
