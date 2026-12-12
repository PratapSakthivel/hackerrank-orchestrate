# Testing and Evaluation

## Running Tests & Evaluator

```powershell
python -m unittest discover -s code/tests -v
python code/evaluation/main.py
```

## Results
- **Unit & Integration Tests**: 5/5 passed (`test_zero_budget`, `test_pending_secondary_excluded`, `test_peer_ad_and_ineligible_scope_excluded`, `test_respects_ad_limit`, `test_sample_case_01`).
- **Full 500-Case Evaluation**: 500/500 PASSED, 0 FAILED (`code/evaluation/evaluation.md`).
- **Usage**: 0 external LLM calls, 0 tokens, $0.00 API cost, 4,000 SQLite queries in 3.871s (`code/evaluation/usage_report.md`).
