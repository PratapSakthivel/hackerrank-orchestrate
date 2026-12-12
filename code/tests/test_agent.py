"""Unit and integration tests for the HackerRank Orchestrate agent."""

import sys
import unittest
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from agent import CampaignAgent
from budget_allocator import allocate_budget
from config import SAMPLE_MARKETING_REQUESTS_CSV
from data_access import DataStore, load_requests
from models import AdLimit, CaseScope, MarketingRequest
from performance_analyzer import CandidatePerformance


class TestBudgetAllocator(unittest.TestCase):
    def _make_req(self, budget: float = 100.0, objective: str = "cost_per_outcome") -> MarketingRequest:
        return MarketingRequest(
            case_id="test_case",
            campaign_id="camp_1",
            question="Test",
            as_of="2026-06-05",
            decision_deadline="2026-06-07",
            budget_usd=budget,
            objective=objective,
            success_event="order",
            outcome_value_usd=None,
            incentive_cost_usd=None,
            secondary_metric="uninstall_rate",
            secondary_operator="<=",
            secondary_limit_pct=10.0,
        )

    def test_zero_budget(self):
        req = self._make_req(budget=0.0)
        scopes = [CaseScope("s1", "test_case", "US", None, "all", "meta", "social", None, None, None, None, 1, 100.0)]
        cands = [
            CandidatePerformance("ad1", "s1", "campaign", 50.0, 1000, 50, 10, 5.0, "USD", "confirmed", 2.0, "confirmed", True, ["d1"], ["o1"], ["sr1"], 1, 50)
        ]
        allocs, unalloc = allocate_budget(req, scopes, cands, [])
        self.assertEqual(allocs, [])
        self.assertEqual(unalloc, 0.0)

    def test_pending_secondary_excluded(self):
        req = self._make_req(budget=100.0)
        scopes = [CaseScope("s1", "test_case", "US", None, "all", "meta", "social", None, None, None, None, 1, 100.0)]
        cands = [
            CandidatePerformance("ad1", "s1", "campaign", 50.0, 1000, 50, 10, 5.0, "USD", "confirmed", None, "pending", None, ["d1"], ["o1"], ["sr1"], 0, 0)
        ]
        allocs, unalloc = allocate_budget(req, scopes, cands, [])
        self.assertEqual(allocs, [])
        self.assertEqual(unalloc, 100.0)

    def test_peer_ad_and_ineligible_scope_excluded(self):
        req = self._make_req(budget=100.0)
        scopes = [CaseScope("s1", "test_case", "US", None, "all", "meta", "social", None, None, None, None, 0, 100.0)]
        cands = [
            CandidatePerformance("ad1", "s1", "peer", 50.0, 1000, 50, 10, 5.0, "USD", "confirmed", 2.0, "confirmed", True, ["d1"], ["o1"], ["sr1"], 1, 50)
        ]
        allocs, unalloc = allocate_budget(req, scopes, cands, [])
        self.assertEqual(allocs, [])
        self.assertEqual(unalloc, 100.0)

    def test_respects_ad_limit(self):
        req = self._make_req(budget=100.0)
        scopes = [CaseScope("s1", "test_case", "US", None, "all", "meta", "social", None, None, None, None, 1, 100.0)]
        cands = [
            CandidatePerformance("ad1", "s1", "campaign", 50.0, 1000, 50, 10, 5.0, "USD", "confirmed", 2.0, "confirmed", True, ["d1"], ["o1"], ["sr1"], 1, 50)
        ]
        limits = [AdLimit("lim1", "s1", "ad1", 40.0, None, "2026-06-01", "2026-06-01", "cap")]
        allocs, unalloc = allocate_budget(req, scopes, cands, limits)
        self.assertEqual(len(allocs), 1)
        self.assertEqual(allocs[0]["allocation_usd"], 40)
        self.assertEqual(unalloc, 60.0)


class TestIntegrationSample(unittest.TestCase):
    def test_sample_case_01(self):
        reqs = load_requests(SAMPLE_MARKETING_REQUESTS_CSV)
        case_01 = next(r for r in reqs if r.case_id == "case_01")
        with DataStore() as store:
            agent = CampaignAgent(store)
            plan = agent.process_request(case_01)
        self.assertEqual(plan.case_id, "case_01")
        total = sum(a["allocation_usd"] for a in plan.allocations) + plan.unallocated_budget_usd
        self.assertAlmostEqual(total, case_01.budget_usd, places=2)
        self.assertTrue(len(plan.evidence_refs) > 0)


if __name__ == "__main__":
    unittest.main()
