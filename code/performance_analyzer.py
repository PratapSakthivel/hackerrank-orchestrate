"""Campaign performance analysis module for primary and secondary metrics."""

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from models import (
    Ad,
    Delivery,
    MarketingRequest,
    OutcomeReport,
    SecondaryReport,
)


@dataclass
class CandidatePerformance:
    ad_id: str
    scope_id: str
    ad_source: str
    spend_usd: float
    impressions: int
    clicks: int
    outcomes: Optional[int]
    primary_value: Optional[float]
    primary_unit: str
    primary_status: str
    secondary_value: Optional[float]
    secondary_status: str
    meets_limit: Optional[bool]
    delivery_ids: List[str]
    outcome_report_ids: List[str]
    secondary_report_ids: List[str]
    secondary_num: int
    secondary_den: int


def _latest_by_delivery(reports: List[Any]) -> Dict[str, Any]:
    """Keep the latest report per delivery_id (ordered by reported_on)."""
    latest: Dict[str, Any] = {}
    for r in reports:
        latest[r.delivery_id] = r
    return latest


def analyze_performance(
    req: MarketingRequest,
    ads: Dict[str, Ad],
    deliveries: List[Delivery],
    outcome_reports: List[OutcomeReport],
    secondary_reports: List[SecondaryReport],
) -> List[CandidatePerformance]:
    """Compute primary and secondary metrics for each (ad_id, scope_id) pair."""
    grouped: Dict[Tuple[str, str], List[Delivery]] = defaultdict(list)
    for d in deliveries:
        grouped[(d.ad_id, d.scope_id)].append(d)

    # Filter outcome reports to the requested success_event (stage == 'outcome')
    matching_outcomes = [
        r
        for r in outcome_reports
        if r.event == req.success_event and r.stage == "outcome"
    ]
    latest_outcome = _latest_by_delivery(matching_outcomes)
    latest_secondary = _latest_by_delivery(secondary_reports)

    results: List[CandidatePerformance] = []
    for (ad_id, scope_id), dels in sorted(grouped.items()):
        ad = ads.get(ad_id)
        ad_source = ad.ad_source if ad else "unknown"
        spend = sum(d.spend_usd for d in dels)
        impressions = sum(d.impressions for d in dels)
        clicks = sum(d.clicks for d in dels)
        d_ids = [d.delivery_id for d in dels]

        # Aggregate outcomes
        out_counts: List[int] = []
        out_pending = False
        out_rep_ids: List[str] = []
        for did in d_ids:
            rep = latest_outcome.get(did)
            if rep:
                out_rep_ids.append(rep.report_id)
                if rep.count is not None:
                    out_counts.append(rep.count)
                elif rep.settles_on:
                    out_pending = True

        if out_counts and not out_pending:
            total_outcomes: Optional[int] = sum(out_counts)
            out_status = "confirmed"
        elif out_pending:
            total_outcomes = None
            out_status = "pending"
        else:
            total_outcomes = None
            out_status = "unavailable"

        # Compute primary metric
        primary_val: Optional[float] = None
        primary_status = out_status
        if req.objective == "cost_per_outcome":
            primary_unit = "USD"
            if out_status == "confirmed" and total_outcomes is not None:
                if total_outcomes > 0:
                    primary_val = round(spend / total_outcomes, 2)
                else:
                    primary_status = "unavailable"
        elif req.objective == "net_value":
            primary_unit = "USD"
            if (
                out_status == "confirmed"
                and total_outcomes is not None
                and req.outcome_value_usd is not None
            ):
                unit_val = req.outcome_value_usd - (req.incentive_cost_usd or 0.0)
                primary_val = round(total_outcomes * unit_val - spend, 2)
            elif out_status == "confirmed":
                primary_status = "unavailable"
        else:  # max_confirmed_outcomes
            primary_unit = "outcomes"
            if out_status == "confirmed" and total_outcomes is not None:
                primary_val = float(total_outcomes)

        # Aggregate secondary metric
        sec_num = 0
        sec_den = 0
        sec_pending = False
        sec_has_data = False
        sec_rep_ids: List[str] = []
        for did in d_ids:
            srep = latest_secondary.get(did)
            if srep:
                sec_rep_ids.append(srep.report_id)
                if srep.numerator is not None and srep.denominator is not None:
                    sec_num += srep.numerator
                    sec_den += srep.denominator
                    sec_has_data = True
                elif srep.settles_on:
                    sec_pending = True

        sec_val: Optional[float] = None
        meets_limit: Optional[bool] = None
        if sec_has_data and not sec_pending and sec_den > 0:
            sec_val = round((sec_num / sec_den) * 100.0, 2)
            sec_status = "confirmed"
            if req.secondary_operator == "<=":
                meets_limit = sec_val <= req.secondary_limit_pct
            elif req.secondary_operator == ">=":
                meets_limit = sec_val >= req.secondary_limit_pct
        elif sec_pending:
            sec_status = "pending"
        else:
            sec_status = "unavailable"

        results.append(
            CandidatePerformance(
                ad_id=ad_id,
                scope_id=scope_id,
                ad_source=ad_source,
                spend_usd=spend,
                impressions=impressions,
                clicks=clicks,
                outcomes=total_outcomes,
                primary_value=primary_val,
                primary_unit=primary_status if primary_val is None and False else primary_unit,
                primary_status=primary_status,
                secondary_value=sec_val,
                secondary_status=sec_status,
                meets_limit=meets_limit,
                delivery_ids=d_ids,
                outcome_report_ids=out_rep_ids,
                secondary_report_ids=sec_rep_ids,
                secondary_num=sec_num,
                secondary_den=sec_den,
            )
        )

    return results
