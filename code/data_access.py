"""Data retrieval module for CSV requests, campaign briefs, and SQLite databases."""

import csv
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from config import DB_PATHS
from models import (
    ABTestRow,
    Ad,
    AdLimit,
    CaseScope,
    Delivery,
    MarketingRequest,
    OutcomeReport,
    SecondaryReport,
    VideoSegmentMetric,
)


def _to_float(val: str) -> Optional[float]:
    val = (val or "").strip()
    return float(val) if val else None


def load_requests(csv_path: Path) -> List[MarketingRequest]:
    """Load marketing requests from a CSV file."""
    requests: List[MarketingRequest] = []
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            requests.append(
                MarketingRequest(
                    case_id=row["case_id"].strip(),
                    campaign_id=row["campaign_id"].strip(),
                    question=row["question"].strip(),
                    as_of=row["as_of"].strip(),
                    decision_deadline=row["decision_deadline"].strip(),
                    budget_usd=float(row["budget_usd"]),
                    objective=row["objective"].strip(),
                    success_event=row["success_event"].strip(),
                    outcome_value_usd=_to_float(row.get("outcome_value_usd", "")),
                    incentive_cost_usd=_to_float(row.get("incentive_cost_usd", "")),
                    secondary_metric=row["secondary_metric"].strip(),
                    secondary_operator=row["secondary_operator"].strip(),
                    secondary_limit_pct=float(row["secondary_limit_pct"]),
                )
            )
    return requests


class DataStore:
    """Provides targeted, cutoff-aware queries across all challenge SQLite databases."""

    def __init__(self, db_paths: Optional[Dict[str, Path]] = None) -> None:
        self.db_paths = db_paths or DB_PATHS
        self._conns: Dict[str, sqlite3.Connection] = {}
        for name, path in self.db_paths.items():
            conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            self._conns[name] = conn

    def close(self) -> None:
        """Close all open SQLite connections."""
        for conn in self._conns.values():
            conn.close()
        self._conns.clear()

    def __enter__(self) -> "DataStore":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def get_case_scopes(self, case_id: str) -> List[CaseScope]:
        """Return all scopes associated with a case_id."""
        cur = self._conns["case_scopes"].execute(
            "SELECT * FROM case_scopes WHERE case_id = ? ORDER BY scope_id",
            (case_id,),
        )
        return [CaseScope(**dict(r)) for r in cur.fetchall()]

    def get_ads_for_campaign(self, campaign_id: str) -> Dict[str, Ad]:
        """Return all ads (campaign and peer) for a campaign_id, keyed by ad_id."""
        cur = self._conns["ads"].execute(
            "SELECT * FROM ads WHERE campaign_id = ?",
            (campaign_id,),
        )
        return {r["ad_id"]: Ad(**dict(r)) for r in cur.fetchall()}

    def get_deliveries_for_scopes(
        self, scope_ids: List[str], as_of: str
    ) -> List[Delivery]:
        """Return deliveries for the given scope_ids on or before as_of."""
        if not scope_ids:
            return []
        placeholders = ",".join("?" for _ in scope_ids)
        sql = (
            f"SELECT * FROM delivery_report "
            f"WHERE scope_id IN ({placeholders}) AND delivery_date <= ? "
            f"ORDER BY delivery_date, delivery_id"
        )
        cur = self._conns["delivery_report"].execute(sql, (*scope_ids, as_of))
        return [Delivery(**dict(r)) for r in cur.fetchall()]

    def get_outcome_reports(
        self, delivery_ids: List[str], as_of: str
    ) -> List[OutcomeReport]:
        """Return outcome reports for delivery_ids reported on or before as_of."""
        if not delivery_ids:
            return []
        placeholders = ",".join("?" for _ in delivery_ids)
        sql = (
            f"SELECT * FROM outcome_reports "
            f"WHERE delivery_id IN ({placeholders}) AND reported_on <= ? "
            f"ORDER BY reported_on, report_id"
        )
        cur = self._conns["outcome_reports"].execute(sql, (*delivery_ids, as_of))
        return [OutcomeReport(**dict(r)) for r in cur.fetchall()]

    def get_secondary_reports(
        self, delivery_ids: List[str], metric: str, as_of: str
    ) -> List[SecondaryReport]:
        """Return secondary reports for delivery_ids and metric reported on or before as_of."""
        if not delivery_ids:
            return []
        placeholders = ",".join("?" for _ in delivery_ids)
        sql = (
            f"SELECT * FROM secondary_reports "
            f"WHERE delivery_id IN ({placeholders}) AND metric = ? AND reported_on <= ? "
            f"ORDER BY reported_on, report_id"
        )
        cur = self._conns["secondary_reports"].execute(sql, (*delivery_ids, metric, as_of))
        return [SecondaryReport(**dict(r)) for r in cur.fetchall()]

    def get_ad_limits(
        self, scope_ids: List[str], as_of: str
    ) -> List[AdLimit]:
        """Return ad limits for scope_ids effective and reported on or before as_of."""
        if not scope_ids:
            return []
        placeholders = ",".join("?" for _ in scope_ids)
        sql = (
            f"SELECT * FROM ad_limits "
            f"WHERE scope_id IN ({placeholders}) AND reported_on <= ? AND effective_on <= ? "
            f"ORDER BY effective_on, limit_id"
        )
        cur = self._conns["ad_limits"].execute(sql, (*scope_ids, as_of, as_of))
        return [AdLimit(**dict(r)) for r in cur.fetchall()]

    def get_ab_tests(
        self, delivery_ids: List[str], as_of: str
    ) -> List[ABTestRow]:
        """Return A/B test rows involving any of the given delivery_ids reported by as_of."""
        if not delivery_ids:
            return []
        placeholders = ",".join("?" for _ in delivery_ids)
        sql = (
            f"SELECT * FROM ab_tests "
            f"WHERE delivery_id IN ({placeholders}) AND reported_on <= ? "
            f"ORDER BY comparison_id, arm_id, delivery_id"
        )
        cur = self._conns["ab_tests"].execute(sql, (*delivery_ids, as_of))
        return [ABTestRow(**dict(r)) for r in cur.fetchall()]

    def get_video_segment_metrics(
        self, delivery_ids: List[str], as_of: str
    ) -> List[VideoSegmentMetric]:
        """Return video segment metrics for delivery_ids reported on or before as_of."""
        if not delivery_ids:
            return []
        placeholders = ",".join("?" for _ in delivery_ids)
        sql = (
            f"SELECT * FROM video_segment_metrics "
            f"WHERE delivery_id IN ({placeholders}) AND reported_on <= ? "
            f"ORDER BY delivery_id, segment_start_ms"
        )
        cur = self._conns["video_segment_metrics"].execute(sql, (*delivery_ids, as_of))
        return [VideoSegmentMetric(**dict(r)) for r in cur.fetchall()]
