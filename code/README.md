# HackerRank Orchestrate December 2026 — Solution

A deterministic, evidence-grounded Python + SQLite marketing budget-allocation agent.

## Setup (Windows PowerShell)

No external Python packages are required (uses Python 3 standard library).

```powershell
python --version
```

## Run Full 500-Case Pipeline

```powershell
python code/main.py
```

This reads `dataset/marketing_requests.csv`, queries all 8 SQLite databases in `dataset/` respecting each request's `as_of` cutoff, and writes `output.csv` at the repository root.

## Run Evaluator & Tests

```powershell
python code/evaluation/main.py
python -m unittest discover -s code/tests -v
```
