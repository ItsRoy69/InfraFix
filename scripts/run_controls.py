#!/usr/bin/env python3
import argparse
import subprocess
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks", default="tasks")
    parser.add_argument("--attempts", type=int, default=3)
    args = parser.parse_args()

    harbor = "harbor"
    task_dirs = sorted(path for path in Path(args.tasks).glob("*") if path.is_dir())
    if not task_dirs:
        raise SystemExit("No tasks found")

    summary = Path("results/controls"); summary.mkdir(parents=True, exist_ok=True)
    rows = ["task,oracle_passes,nop_passes,deterministic"]
    for task in task_dirs:
        oracle = []
        nop = []
        for _ in range(args.attempts):
            oracle.append(subprocess.run([harbor, "run", "-p", str(task), "-a", "oracle"], check=False).returncode == 0)
        nop_pass = subprocess.run([harbor, "run", "-p", str(task), "-a", "nop"], check=False).returncode == 0
        oracle_passes = sum(oracle)
        rows.append(f"{task.name},{oracle_passes}/{args.attempts},{int(nop_pass)},{oracle_passes == args.attempts}")

    (summary / "controls.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(summary / "controls.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
