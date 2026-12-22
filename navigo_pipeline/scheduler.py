"""Lightweight recurring scheduler for keeping volatile visa rules and university data synced."""

from __future__ import annotations

import argparse
import time
from datetime import datetime, timezone

from navigo_pipeline.orchestrator import load_config, run_pipeline


CADENCE_SECONDS = {
    "daily": 24 * 60 * 60,
    "weekly": 7 * 24 * 60 * 60,
}


def run_scheduler(config_path: str = "config/sources.yaml", once: bool = False) -> None:
    """Continuously run scraper bots according to configured daily/weekly cadences."""
    cfg = load_config(config_path)
    schedules = cfg.get("schedules", {})
    last_run_at: dict[str, float] = {}

    while True:
        now = time.monotonic()
        due_bots: list[str] = []
        for bot_name, cadence in schedules.items():
            interval = CADENCE_SECONDS.get(cadence, CADENCE_SECONDS["daily"])
            prev = last_run_at.get(bot_name)
            if prev is None or (now - prev) >= interval:
                due_bots.append(bot_name)

        if due_bots:
            print(f"[{datetime.now(timezone.utc).isoformat()}] Running due bots: {due_bots}")
            result = run_pipeline(config_path=config_path, bot_names=due_bots)
            print(f"Sync complete: {result['changes_detected']} change(s), {len(result['errors'])} error(s)")
            for b in due_bots:
                last_run_at[b] = time.monotonic()

        if once:
            break
        time.sleep(300)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Background scheduler for Navigo scraper team.")
    parser.add_argument("--once", action="store_true", help="Run one due pass and exit.")
    parser.add_argument("--config", default="config/sources.yaml")
    args = parser.parse_args()
    run_scheduler(config_path=args.config, once=args.once)
