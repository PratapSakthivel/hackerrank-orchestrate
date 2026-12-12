"""A/B testing and comparison analysis module."""

from collections import defaultdict
from typing import Any, Dict, List

from models import ABTestRow, Delivery, MarketingRequest, OutcomeReport, SecondaryReport


def analyze_comparisons(
    req: MarketingRequest,
    ab_rows: List[ABTestRow],
    deliveries: List[Delivery],
    outcome_reports: List[OutcomeReport],
    secondary_reports: List[SecondaryReport],
    creative_recs: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Analyze completed A/B tests and propose follow-up tests when warranted."""
    comparisons: List[Dict[str, Any]] = []

    del_map = {d.delivery_id: d for d in deliveries}
    out_map = {
        r.delivery_id: r
        for r in outcome_reports
        if r.event == req.success_event and r.stage == "outcome"
    }
    sec_map = {r.delivery_id: r for r in secondary_reports}

    by_comp: Dict[str, List[ABTestRow]] = defaultdict(list)
    for row in ab_rows:
        by_comp[row.comparison_id].append(row)

    for comp_id, rows in sorted(by_comp.items()):
        arms_dict: Dict[str, List[ABTestRow]] = defaultdict(list)
        for r in rows:
            arms_dict[r.arm_id].append(r)

        arm_ids = sorted(arms_dict.keys())
        varied = sorted({r.changed_element for r in rows if r.changed_element})
        held_fixed = sorted({r.held_fixed for r in rows if r.held_fixed})

        arm_summaries: List[str] = []
        for aid in arm_ids:
            d_ids = [r.delivery_id for r in arms_dict[aid]]
            spend = sum(del_map[did].spend_usd for did in d_ids if did in del_map)
            outcomes = sum(
                out_map[did].count
                for did in d_ids
                if did in out_map and out_map[did].count is not None
            )
            sec_num = sum(
                sec_map[did].numerator
                for did in d_ids
                if did in sec_map and sec_map[did].numerator is not None
            )
            sec_den = sum(
                sec_map[did].denominator
                for did in d_ids
                if did in sec_map and sec_map[did].denominator is not None
            )
            cpo_str = f"${spend / outcomes:.2f}/outcome" if outcomes > 0 else "N/A"
            sec_str = f"{(sec_num / sec_den) * 100:.2f}%" if sec_den > 0 else "pending"
            arm_summaries.append(
                f"{aid}: spend=${spend:.0f}, outcomes={outcomes} ({cpo_str}), "
                f"{req.secondary_metric}={sec_str}"
            )

        comparisons.append(
            {
                "status": "analyzed",
                "comparison_id": comp_id,
                "arms": arm_ids,
                "varied": varied,
                "held_fixed": held_fixed,
                "finding": "; ".join(arm_summaries) + ".",
            }
        )

    # Propose a follow-up test if creative recommendations exist
    if creative_recs:
        rec = creative_recs[0]
        comparisons.append(
            {
                "status": "proposed",
                "comparison_id": None,
                "arms": ["current creative", f"edited {rec['element']} ({rec.get('reference', 'new')})"],
                "varied": [rec["element"]],
                "held_fixed": ["audience", "placement", "offer", "CTA"],
                "decision_rule": (
                    f"Switch if the edit improves {req.objective} and keeps "
                    f"{req.secondary_metric} {req.secondary_operator} {req.secondary_limit_pct}%."
                ),
            }
        )

    return comparisons
