# Dataset and Database Guide

## CSV Files
- `dataset/marketing_requests.csv`: 500 scored requests (`case_id`, `campaign_id`, `as_of`, `budget_usd`, `objective`, `success_event`, `secondary_metric`, `secondary_operator`, `secondary_limit_pct`).
- `dataset/sample_marketing_requests.csv` & `dataset/sample_output.csv`: 37 worked examples.

## SQLite Databases (8 total)
1. `case_scopes.sqlite` (`case_scopes`, 1,239 rows): Maps `case_id` to `scope_id`, `eligible` (0/1), `max_spend_usd`, market/audience/platform/channel.
2. `ads.sqlite` (`ads`, 221 rows): Maps `ad_id` to `campaign_id`, `ad_source` (`campaign` or `peer`), `ad_copy`, `cta`, `media_path`.
3. `delivery_report.sqlite` (`delivery_report`, 2,155 rows): Joins `scope_id` and `ad_id` via `delivery_id`, with `delivery_date`, `impressions`, `clicks`, `spend_usd`.
4. `outcome_reports.sqlite` (`outcome_reports`, 4,571 rows): Funnel and outcome counts by `delivery_id`, `event`, `stage`, `reported_on`, `settles_on`.
5. `secondary_reports.sqlite` (`secondary_reports`, 2,193 rows): `numerator`, `denominator`, `window_days`, `reported_on`, `settles_on` per `delivery_id` and `metric`.
6. `ad_limits.sqlite` (`ad_limits`, 792 rows): Per-`(scope_id, ad_id)` `max_spend_usd` and `remaining_capacity`.
7. `ab_tests.sqlite` (`ab_tests`, 210 rows): `comparison_id`, `arm_id`, `delivery_id`, `changed_element`, `held_fixed`, `reported_on`.
8. `video_segment_metrics.sqlite` (`video_segment_metrics`, 594 rows): `segment_start_ms`, `segment_end_ms`, `playbacks_at_start`, `playbacks_at_end`, `cta_clicks`.
