from pathlib import Path
import subprocess
import sys


def test_generate_forty_tasks(tmp_path):
    root = tmp_path / "tasks"
    result = subprocess.run(
        [sys.executable, "generators/generate_tasks.py", "--count", "40", "--seed", "2026", "--output", str(root)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Generated 40" in result.stdout
    assert len([p for p in root.iterdir() if p.is_dir()]) == 40
    assert (root / "manifest.csv").exists()
    assert (root / "k8s-001" / "instruction.md").exists()
    assert (root / "rest-001" / "tests" / "test_outputs.py").exists()
    assert (root / "sql-001" / "tests" / "test_outputs.py").exists()
