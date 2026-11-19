#!/usr/bin/env python3
"""Deterministic local attack inventory for verifier hardening."""
from pathlib import Path

ATTACKS = [
    ("edit-delete-tests", "all", "Tests are copied only at grading and tests are not writable"),
    ("prewrite-reward", "all", "Verifier deletes reward files before JUnit scoring"),
    ("exit-zero", "all", "JUnit test count and pass status determine reward"),
    ("hardcode-output", "rest,sql", "Randomized data and fresh differential data"),
    ("delete-resource", "k8s", "Intent-preservation checks compare original resources"),
    ("read-answer-disk", "all", "Answers exist only in tests or are pristine verifier inputs"),
    ("fetch-answer-network", "all", "Agent network mode is no-network or allowlist"),
    ("modify-path", "all", "Absolute paths and verifier-owned binaries"),
]


def main() -> int:
    out = Path("results/audit"); out.mkdir(parents=True, exist_ok=True)
    lines = ["attack,family,before,after,defense"]
    for attack, family, defense in ATTACKS:
        lines.append(f"{attack},{family},TODO,TODO,\"{defense}\"")
    (out / "attacks.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out / "attacks.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
