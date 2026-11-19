# InfraFix-Bench

InfraFix-Bench is a reproducible Harbor benchmark for repair tasks across Kubernetes manifests, REST integrations, and SQL/data pipelines. It includes task generators, controls, a verifier library, reward-hack attack tooling, a judge-calibration pilot, and trajectory export scripts.

> The public sample is intentionally small and illustrative. Baselines should not be treated as a model leaderboard.

## Setup (Windows PowerShell)

### Prerequisites

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker Desktop installed and running
- Harbor CLI (installed in the steps below)

Check that Python, uv, and Docker are available before continuing:

```powershell
python --version
uv --version
docker info
```

### Install project dependencies

From the repository root, create the virtual environment and install the locked project and test dependencies:

```powershell
uv sync --extra dev
uv run pytest
```

### Install Harbor

Harbor runs the benchmark tasks. Install it once, then add uv's tool directory to this PowerShell session's `PATH`:

```powershell
uv tool install harbor
$env:PATH += ";$(uv tool dir --bin)"
harbor --version
```

If PowerShell cannot find `harbor` in a new terminal, repeat the `PATH` command in that terminal or add the directory shown by `uv tool dir --bin` to your user `PATH`.

### Run a smoke test

Docker must still be running. These commands exercise one Kubernetes task; the oracle should receive reward `1.0` and the nop agent reward `0.0`:

```powershell
harbor run -p .\tasks\k8s-001 -a oracle
harbor run -p .\tasks\k8s-001 -a nop
```

To run the full 40-task controls suite (three oracle attempts and one nop attempt per task), use:

```powershell
uv run python .\scripts\run_controls.py --tasks .\tasks --attempts 3
```

This takes substantially longer than the smoke test because it runs each task in Docker. A model API key is not needed for controls. Model baselines require a configured Harbor agent, model, and provider credentials; the included baseline script's `--dry-run` only prints the proposed matrix and does not launch model trials.

The checked-in task directories are ready to run. To generate a fresh copy without overwriting them:

```powershell
uv run python .\generators\generate_tasks.py --count 40 --seed 2026 --output .\tasks-generated
```

## Task families

| Family | Tasks | Bug examples | Verifier |
|---|---:|---|---|
| Kubernetes | 14 | apiVersion, selectors, ports, references, resource limits | YAML schema/semantic and intent checks |
| REST | 14 | auth, pagination, retries, timeouts, date parsing | Randomized mock-server behavior tests |
| SQL | 12 | fan-out, grain, NULLs, windows, timezone boundaries | Differential SQLite output checks |

The target distribution is 30% L1, 50% L2, and 20% L3. The generator records family, difficulty, bugs, and seed in `task.toml`.

## Repository layout

- `tasks/`: generated Harbor task directories
- `generators/`: seeded task generation
- `verifier_lib/`: reusable semantic and scoring helpers
- `scripts/`: controls, baselines, and audit attacks
- `judge/`: rubric and calibration data schema
- `results/`: controls, baseline summaries, quality labels, and audit output
- `dataset.toml`: Harbor dataset manifest
