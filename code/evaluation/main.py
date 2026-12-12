"""Evaluator for HackerRank Orchestrate output.csv and usage reporting."""

import csv
import json
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from config import (
    DEFAULT_OUTPUT_CSV,
    EVALUATION_DIR,
    EVALUATION_MD,
    MARKETING_REQUESTS_CSV,
    OUTPUT_COLUMNS,
    USAGE_REPORT_MD,
)
from data_access import DataStore, load_requests


def evaluate(
    requests_csv: Path = MARKETING_REQUESTS_CSV,
    output_csv: Path = DEFAULT_OUTPUT_CSV,
) -> bool:
    """Validate output.csv against all challenge requirements and write reports."""
    requests = load_requests(requests_csv)
    req_map = {r.case_id: r for r in requests}

    with open(output_csv, "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        rows = list(reader)

    header_ok = header == OUTPUT_COLUMNS
    seen_ids = set()
    duplicate_ids = []
    verdicts = []
    passed = 0
    failed = 0

    with DataStore() as store:
        for row in rows:
            if len(row) != len(OUTPUT_COLUMNS):
                failed += 1
                verdicts.append((row[0] if row else "UNKNOWN", "FAIL", "Wrong column count"))
                continue

            data = dict(zip(OUTPUT_COLUMNS, row))
            cid = data["case_id"]
            if cid in seen_ids:
                duplicate_ids.append(cid)
            seen_ids.add(cid)

            req = req_map.get(cid)
            if not req:
                failed += 1
                verdicts.append((cid, "FAIL", "Unknown case_id"))
                continue

            reasons = []
            # Validate JSON fields
            parsed = {}
            for col in OUTPUT_COLUMNS:
                if col.endswith("_json"):
                    try:
                        val = json.loads(data[col])
                        if not isinstance(val, list):
                            reasons.append(f"{col} is not a JSON array")
                        parsed[col] = val
                    except json.JSONDecodeError as exc:
                        reasons.append(f"{col} invalid JSON: {exc}")

            if not reasons:
                # Budget reconciliation
                allocs = parsed["allocations_json"]
                total_alloc = sum(float(a.get("allocation_usd", 0)) for a in allocs)
                unalloc = float(data["unallocated_budget_usd"])
                if abs((total_alloc + unalloc) - req.budget_usd) > 0.01:
                    reasons.append(
                        f"Budget mismatch: alloc={total_alloc} + unalloc={unalloc} != {req.budget_usd}"
                    )

                # Eligibility & secondary limit check
                scopes = {s.scope_id: s for s in store.get_case_scopes(cid)}
                ads = store.get_ads_for_campaign(req.campaign_id)
                dm_map = {
                    (d["ad_variant_id"], d["scope"]["scope_id"]): d
                    for d in parsed["decision_metrics_json"]
                }

                for a in allocs:
                    aid = a.get("ad_variant_id")
                    sid = a.get("scope", {}).get("scope_id")
                    sc = scopes.get(sid)
                    if not sc or sc.eligible != 1:
                        reasons.append(f"Ineligible scope {sid}")
                    ad = ads.get(aid)
                    if not ad or ad.ad_source != "campaign":
                        reasons.append(f"Non-campaign or missing ad {aid}")
                    dm = dm_map.get((aid, sid))
                    if not dm or dm.get("secondary", {}).get("meets_limit") is not True:
                        reasons.append(f"Secondary limit not met for {aid} in {sid}")

                if not parsed["evidence_refs_json"]:
                    reasons.append("Empty evidence_refs_json")
                if not data["rationale"].strip():
                    reasons.append("Empty rationale")

            if reasons:
                failed += 1
                verdicts.append((cid, "FAIL", "; ".join(reasons)))
            else:
                passed += 1
                verdicts.append((cid, "PASS", "All schema, budget, eligibility, secondary, and evidence checks passed."))

    missing_ids = [r.case_id for r in requests if r.case_id not in seen_ids]

    # Write evaluation.md
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Evaluation Report",
        "",
        "## Summary",
        "",
        f"- **Total Scored Cases**: {len(requests)}",
        f"- **Output Rows**: {len(rows)}",
        f"- **Header Valid**: {header_ok}",
        f"- **Missing Case IDs**: {len(missing_ids)}",
        f"- **Duplicate Case IDs**: {len(duplicate_ids)}",
        f"- **Passed**: {passed}",
        f"- **Failed**: {failed}",
        "",
        "## Per-Case Verdicts",
        "",
        "| case_id | verdict | reason |",
        "| --- | --- | --- |",
    ]
    for cid, v, reason in verdicts:
        lines.append(f"| {cid} | {v} | {reason} |")

    EVALUATION_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Write usage_report.md
    stats_path = EVALUATION_DIR / "last_run_stats.json"
    if stats_path.exists():
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
    else:
        stats = {}

    cases = stats.get("cases_processed", len(rows))
    model_calls = stats.get("model_calls", 0)
    in_tok = stats.get("input_tokens", 0)
    out_tok = stats.get("output_tokens", 0)
    tool_calls = stats.get("tool_calls", 0)
    dur = stats.get("duration_seconds", 0.0)

    usage_lines = [
        "# Token Usage and Cost Report",
        "",
        "## Execution Summary",
        "",
        "The solution uses a deterministic Python + SQLite analytical pipeline with no external LLM API calls.",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        "| Model Providers | None (deterministic local pipeline) |",
        "| Model Names | N/A |",
        f"| Cases Processed | {cases} |",
        f"| Total Model Calls | {model_calls} |",
        f"| Input Tokens | {in_tok} |",
        f"| Output Tokens | {out_tok} |",
        f"| Total Tokens | {in_tok + out_tok} |",
        f"| Average Tokens per Request | {((in_tok + out_tok) / cases) if cases else 0:.2f} |",
        "| Estimated Total Cost (USD) | $0.00 |",
        "| Estimated Cost per Request (USD) | $0.00 |",
        f"| Total Database/Tool Calls | {tool_calls} |",
        f"| Total Processing Duration | {dur}s |",
        "",
    ]
    USAGE_REPORT_MD.write_text("\n".join(usage_lines), encoding="utf-8")

    print(f"Evaluation complete: {passed}/{len(requests)} PASSED, {failed} FAILED")
    return failed == 0 and header_ok and not missing_ids and not duplicate_ids


if __name__ == "__main__":
    ok = evaluate()
    sys.exit(0 if ok else 1)
