#!/usr/bin/env python3
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def score(junit_path: Path, reward_path: Path) -> float:
    root = ET.parse(junit_path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    tests = sum(int(suite.attrib.get("tests", "0")) for suite in suites)
    failures = sum(int(suite.attrib.get("failures", "0")) for suite in suites)
    errors = sum(int(suite.attrib.get("errors", "0")) for suite in suites)
    skipped = sum(int(suite.attrib.get("skipped", "0")) for suite in suites)
    reward = 1.0 if tests > 0 and failures == 0 and errors == 0 and skipped == 0 else 0.0
    reward_path.write_text(str(reward), encoding="utf-8")
    return reward


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: score_from_junit.py JUNIT_XML REWARD_FILE")
    score(Path(sys.argv[1]), Path(sys.argv[2]))
