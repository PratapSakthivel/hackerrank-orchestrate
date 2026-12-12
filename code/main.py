"""CLI entry point to run the campaign budget-allocation agent."""

import argparse
import json
import logging
from pathlib import Path

from agent import CampaignAgent
from config import DEFAULT_OUTPUT_CSV, EVALUATION_DIR, MARKETING_REQUESTS_CSV
from data_access import DataStore, load_requests
from output_writer import write_output_csv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("main")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the HackerRank Orchestrate campaign budget-allocation agent."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=MARKETING_REQUESTS_CSV,
        help="Path to marketing_requests.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_CSV,
        help="Path to output.csv",
    )
    args = parser.parse_args()

    logger.info("Loading requests from %s", args.input)
    requests = load_requests(args.input)
    logger.info("Loaded %d requests", len(requests))

    with DataStore() as store:
        agent = CampaignAgent(store)
        plans = agent.run_all(requests)

    write_output_csv(plans, args.output)
    logger.info("Wrote %d plans to %s", len(plans), args.output)
    logger.info("Run stats: %s", agent.stats)

    # Save run stats for usage_report.md
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    stats_path = EVALUATION_DIR / "last_run_stats.json"
    stats_path.write_text(json.dumps(agent.stats, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
