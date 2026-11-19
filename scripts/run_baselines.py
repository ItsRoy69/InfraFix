#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--attempts", type=int, default=3)
    args = parser.parse_args()

    matrix = [
        {"config": 1, "agent": "claude-code", "model": "<frontier-model>"},
        {"config": 2, "agent": "mini-swe-agent", "model": "<frontier-model>"},
        {"config": 3, "agent": "mini-swe-agent", "model": "<small-open-model>"},
    ]
    print(json.dumps({"dry_run": args.dry_run, "attempts": args.attempts, "matrix": matrix}, indent=2))
    Path("results/baselines").mkdir(parents=True, exist_ok=True)
    (Path("results/baselines") / "matrix.json").write_text(
        json.dumps({"attempts": args.attempts, "matrix": matrix}, indent=2),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
