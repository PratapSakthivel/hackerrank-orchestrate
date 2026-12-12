# Project Architecture

## Overview

The agent processes each marketing request independently through a deterministic, evidence-grounded pipeline implemented in Python 3 using `sqlite3` and `csv`.

```mermaid
flowchart TD
    A["dataset/marketing_requests.csv"] --> B["data_access.py (DataStore)"]
    B -->|"as_of cutoff queries"| C["SQLite Databases (8 DBs)"]
    B --> D["performance_analyzer.py"]
    B --> E["creative_analyzer.py"]
    D --> F["ab_test_analyzer.py"]
    E --> F
    D --> G["budget_allocator.py"]
    G --> H["agent.py (CampaignAgent)"]
    F --> H
    E --> H
    H --> I["output_writer.py"]
    I --> J["output.csv (500 rows)"]
    J --> K["evaluation/main.py"]
    K --> L["evaluation.md & usage_report.md"]
```

## Module Communication

1. `main.py` loads `MarketingRequest` objects via `data_access.load_requests()` and opens `DataStore`.
2. `CampaignAgent.process_request()` queries `DataStore` for scopes, ads, deliveries, outcome reports, secondary reports, ad limits, A/B tests, and video segment metrics—all filtered by `as_of`.
3. `performance_analyzer.py` aggregates metrics per `(ad_id, scope_id)` and determines `confirmed` / `pending` / `unavailable` status and `meets_limit`.
4. `creative_analyzer.py` inspects `video_segment_metrics` to surface high-engagement segments.
5. `ab_test_analyzer.py` summarizes completed A/B comparisons and proposes follow-up tests.
6. `budget_allocator.py` ranks eligible, secondary-compliant campaign ads and allocates budget within `case_scopes.max_spend_usd` and `ad_limits.max_spend_usd`.
7. `output_writer.py` serializes `CasePlan` objects to `output.csv` with UTF-8, LF line endings, and compact JSON.
