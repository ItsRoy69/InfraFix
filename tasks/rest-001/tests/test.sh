#!/bin/bash
set -u
mkdir -p /logs/verifier
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json
cd /tests
python3 -m pytest -q --junitxml=/logs/verifier/junit.xml test_outputs.py >/logs/verifier/pytest.log 2>&1
python3 /tests/score_from_junit.py /logs/verifier/junit.xml /logs/verifier/reward.txt
