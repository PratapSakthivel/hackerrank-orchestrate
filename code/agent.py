"""Main campaign budget-allocation agent orchestrator."""

import logging
import time
from typing import Any, Dict, List

from ab_test_analyzer import analyze_comparisons
from budget_allocator import allocate_budget
from creative_analyzer import analyze_creatives
from data_access import DataStore
from models import CasePlan, MarketingRequest
from performance_analyzer import analyze_performance

logger = logging.getLogger(__name__)


class CampaignAgent:
    """Evidence-grounded marketing budget-allocation agent."""

    def __init__(self, store: DataStore) -> None:
        self.store = store
        self.stats: Dict[str, Any] = {
            "cases_processed": 0,
            "model_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "tool_calls": 0,
            "duration_seconds": 0.0,
        }

    def process_request(self, req: MarketingRequest) -> CasePlan:
        """Process a single MarketingRequest into a CasePlan."""
        scopes = self.store.get_case_scopes(req.case_id)
        scope_ids = [s.scope_id for s in scopes]
        ads = self.store.get_ads_for_campaign(req.campaign_id)
        deliveries = self.store.get_deliveries_for_scopes(scope_ids, req.as_of)
        delivery_ids = [d.delivery_id for d in deliveries]

        outcome_reports = self.store.get_outcome_reports(delivery_ids, req.as_of)
        secondary_reports = self.store.get_secondary_reports(
            delivery_ids, req.secondary_metric, req.as_of
        )
        ad_limits = self.store.get_ad_limits(scope_ids, req.as_of)
        ab_rows = self.store.get_ab_tests(delivery_ids, req.as_of)
        video_segments = self.store.get_video_segment_metrics(delivery_ids, req.as_of)
        self.stats["tool_calls"] += 8

        candidates = analyze_performance(
            req, ads, deliveries, outcome_reports, secondary_reports
        )
        creative_recs = analyze_creatives(ads, deliveries, video_segments)
        comparisons = analyze_comparisons(
            req, ab_rows, deliveries, outcome_reports, secondary_reports, creative_recs
        )
        allocations, unallocated = allocate_budget(req, scopes, candidates, ad_limits)

        # Build decision_metrics_json
        decision_metrics: List[Dict[str, Any]] = []
        for c in candidates:
            if c.ad_source != "campaign":
                continue
            decision_metrics.append(
                {
                    "ad_variant_id": c.ad_id,
                    "scope": {"scope_id": c.scope_id},
                    "primary": {
                        "name": req.objective,
                        "value": c.primary_value,
                        "unit": c.primary_unit,
                        "status": c.primary_status,
                    },
                    "secondary": {
                        "name": req.secondary_metric,
                        "value": c.secondary_value,
                        "unit": "percent",
                        "status": c.secondary_status,
                        "operator": req.secondary_operator,
                        "limit": req.secondary_limit_pct,
                        "meets_limit": c.meets_limit,
                    },
                }
            )

        # Build evidence_refs_json
        evidence_refs: List[Dict[str, str]] = [
            {
                "source_id": req.case_id,
                "detail": (
                    f"Budget ${req.budget_usd:.0f}, objective {req.objective}, "
                    f"limit {req.secondary_metric} {req.secondary_operator} {req.secondary_limit_pct}% "
                    f"as of {req.as_of}."
                ),
            }
        ]
        for c in candidates:
            if c.ad_source != "campaign":
                continue
            for rid in c.outcome_report_ids:
                evidence_refs.append(
                    {
                        "source_id": rid,
                        "detail": f"{c.ad_id} in {c.scope_id}: outcomes={c.outcomes}, spend=${c.spend_usd:.0f}.",
                    }
                )
            for srid in c.secondary_report_ids:
                evidence_refs.append(
                    {
                        "source_id": srid,
                        "detail": (
                            f"{c.ad_id} in {c.scope_id}: {req.secondary_metric} "
                            f"({c.secondary_num}/{c.secondary_den}, status={c.secondary_status})."
                        ),
                    }
                )
        for lim in ad_limits:
            if lim.max_spend_usd is not None:
                evidence_refs.append(
                    {
                        "source_id": lim.limit_id,
                        "detail": f"{lim.ad_id} in {lim.scope_id} capped at ${lim.max_spend_usd:.0f} ({lim.reason}).",
                    }
                )
        for comp in comparisons:
            if comp.get("comparison_id"):
                evidence_refs.append(
                    {
                        "source_id": comp["comparison_id"],
                        "detail": comp["finding"],
                    }
                )
        for rec in creative_recs:
            if rec.get("source_id"):
                evidence_refs.append(
                    {
                        "source_id": rec["source_id"],
                        "detail": f"Creative segment {rec.get('reference', '')} for {rec['ad_variant_id']}.",
                    }
                )

        # Build rationale
        if allocations:
            alloc_desc = ", ".join(
                f"{a['ad_variant_id']} in {a['scope']['scope_id']} (${a['allocation_usd']})"
                for a in allocations
            )
            rationale = (
                f"Allocated budget to {alloc_desc} based on confirmed {req.objective} "
                f"and compliance with {req.secondary_metric} {req.secondary_operator} {req.secondary_limit_pct}%. "
                f"Left ${unallocated:.0f} unallocated due to scope/ad caps or unconfirmed/non-compliant alternatives."
            )
        else:
            rationale = (
                f"Left full ${req.budget_usd:.0f} unallocated because no eligible campaign ad "
                f"had confirmed {req.objective} and passed {req.secondary_metric} "
                f"{req.secondary_operator} {req.secondary_limit_pct}% by {req.as_of}."
            )

        self.stats["cases_processed"] += 1
        return CasePlan(
            case_id=req.case_id,
            allocations=allocations,
            unallocated_budget_usd=unallocated,
            decision_metrics=decision_metrics,
            creative_recommendations=creative_recs,
            comparisons=comparisons,
            evidence_refs=evidence_refs,
            rationale=rationale,
        )

    def run_all(self, requests: List[MarketingRequest]) -> List[CasePlan]:
        """Process all requests and record total duration."""
        start = time.perf_counter()
        plans = [self.process_request(r) for r in requests]
        self.stats["duration_seconds"] = round(time.perf_counter() - start, 3)
        return plans
