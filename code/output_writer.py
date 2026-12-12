"""CSV output writer enforcing UTF-8, LF line endings, and compact JSON."""

import csv
import json
from pathlib import Path
from typing import List

from config import OUTPUT_COLUMNS
from models import CasePlan


def _compact_json(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def write_output_csv(plans: List[CasePlan], output_path: Path) -> None:
    """Write CasePlan list to output.csv with exact required schema."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8", newline="\n") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(OUTPUT_COLUMNS)
        for p in plans:
            unalloc = (
                str(int(p.unallocated_budget_usd))
                if float(p.unallocated_budget_usd).is_integer()
                else str(round(p.unallocated_budget_usd, 2))
            )
            writer.writerow(
                [
                    p.case_id,
                    _compact_json(p.allocations),
                    unalloc,
                    _compact_json(p.decision_metrics),
                    _compact_json(p.creative_recommendations),
                    _compact_json(p.comparisons),
                    _compact_json(p.evidence_refs),
                    p.rationale,
                ]
            )
