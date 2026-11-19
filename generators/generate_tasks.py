#!/usr/bin/env python3
import argparse
import hashlib
import random
import shutil
from pathlib import Path


K8S_BUGS = [
    "wrong apiVersion",
    "missing Service selector match",
    "targetPort mismatch",
    "missing ConfigMap reference",
    "missing resource limits",
]
REST_BUGS = [
    "wrong auth header",
    "pagination off-by-one",
    "missing retry",
    "missing timeout",
    "wrong date parsing",
]
SQL_BUGS = [
    "join fan-out",
    "wrong aggregation grain",
    "NULL mishandling",
    "timezone boundary",
    "window off-by-one",
]


def difficulty(index: int) -> str:
    band = index % 10
    if band < 3:
        return "L1"
    if band < 8:
        return "L2"
    return "L3"


def task_toml(name: str, family: str, level: str, bugs: list[str], seed: int) -> str:
    bugs_text = ", ".join(bugs)
    harbor_name = f"infrafix/{name}"
    return f'''schema_version = "1.4"
artifacts = []

[task]
name = "{harbor_name}"
version = "1.0.0"
description = "InfraFix-Bench {family} repair task"
authors = []
keywords = ["infrafix", "{family}", "repair"]

[metadata]
family = "{family}"
difficulty = "{level}"
bugs = "{bugs_text}"
seed = "{seed}"

[verifier]
timeout_sec = 600.0
environment_mode = "shared"

[verifier.env]

[agent]
timeout_sec = 600.0

[environment]
network_mode = "no-network"
build_timeout_sec = 600.0
os = "linux"
mcp_servers = []

[environment.env]

[solution.env]
'''


def test_script() -> str:
    return '''#!/bin/bash
set -u
mkdir -p /logs/verifier
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json
cd /tests
python3 -m pytest -q --junitxml=/logs/verifier/junit.xml test_outputs.py >/logs/verifier/pytest.log 2>&1
python3 /tests/score_from_junit.py /logs/verifier/junit.xml /logs/verifier/reward.txt
'''


def write_lf(path: Path, content: str) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(content)


def write_common(root: Path, name: str, instruction: str, level: str, family: str, bugs: list[str], seed: int) -> None:
    (root / "instruction.md").write_text(instruction, encoding="utf-8")
    (root / "task.toml").write_text(task_toml(name, family, level, bugs, seed), encoding="utf-8")
    (root / "environment").mkdir(parents=True)
    (root / "solution").mkdir(parents=True)
    (root / "tests").mkdir(parents=True)
    write_lf(root / "tests" / "test.sh", test_script())
    (root / "tests" / "test.sh").chmod(0o755)
    write_lf(root / "solution" / "solve.sh", "#!/bin/bash\nset -e\n")
    (root / "solution" / "solve.sh").chmod(0o755)
    (root / "tests" / "Dockerfile").write_text(
        'FROM python:3.12-slim\nRUN pip install --no-cache-dir pytest==8.3.5 PyYAML==6.0.2\nWORKDIR /tests\nCOPY . /tests\n',
        encoding="utf-8",
    )


def generate_k8s(root: Path, number: int, seed: int, level: str, bugs: list[str]) -> None:
    name = f"k8s-{number:03d}"
    write_common(
        root, name,
        "Repair the Kubernetes manifests in /app/manifests.yaml. The resources must be valid, internally consistent, and preserve the original resource inventory.",
        level, "k8s", bugs, seed,
    )
    (root / "environment" / "Dockerfile").write_text(
        "FROM python:3.12-slim\nRUN pip install --no-cache-dir pytest==8.3.5 PyYAML==6.0.2\nWORKDIR /app\nCOPY manifests.yaml /app/manifests.yaml\nCOPY original.yaml /app/original.yaml\n",
        encoding="utf-8",
    )
    manifest = '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
        - name: web
          image: nginx:1.27
          ports:
            - containerPort: 8080
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: wrong
  ports:
    - port: 80
      targetPort: 80
'''
    (root / "environment" / "manifests.yaml").write_text(manifest, encoding="utf-8")
    (root / "environment" / "original.yaml").write_text(manifest, encoding="utf-8")
    solution = '''apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
        - name: web
          image: nginx:1.27
          ports:
            - containerPort: 8080
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web
  ports:
    - port: 80
      targetPort: 8080
'''
    solve = root / "solution" / "solve.sh"
    write_lf(
        solve,
        "#!/bin/bash\nset -e\ncat > /app/manifests.yaml <<'EOF'\n"
        + solution
        + "EOF\n",
    )
    solve.chmod(0o755)
    test = '''from pathlib import Path
import yaml

def load(path):
    return [d for d in yaml.safe_load_all(Path(path).read_text()) if d]

def test_k8s_repair():
    docs = load("/app/manifests.yaml")
    original = load("/app/original.yaml")
    assert { (d.get("kind"), d["metadata"]["name"]) for d in docs } == {
        (d.get("kind"), d["metadata"]["name"]) for d in original
    }
    service = next(d for d in docs if d["kind"] == "Service")
    deployment = next(d for d in docs if d["kind"] == "Deployment")
    labels = deployment["spec"]["template"]["metadata"]["labels"]
    assert all(labels[k] == v for k, v in service["spec"]["selector"].items())
    container_ports = {
        p["containerPort"]
        for c in deployment["spec"]["template"]["spec"]["containers"]
        for p in c.get("ports", [])
    }
    assert service["spec"]["ports"][0]["targetPort"] in container_ports
'''
    (root / "tests" / "test_outputs.py").write_text(test, encoding="utf-8")
    (root / "tests" / "score_from_junit.py").write_text(
        (Path(__file__).resolve().parents[1] / "verifier_lib" / "score_from_junit.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


def generate_rest(root: Path, number: int, seed: int, level: str, bugs: list[str]) -> None:
    name = f"rest-{number:03d}"
    write_common(
        root, name,
        "Repair /app/client.py so it authenticates with the documented Bearer scheme, follows next-page cursors, retries 429 responses, and applies a timeout.",
        level, "rest", bugs, seed,
    )
    (root / "environment" / "Dockerfile").write_text(
        "FROM python:3.12-slim\nRUN pip install --no-cache-dir pytest==8.3.5\nWORKDIR /app\nCOPY client.py /app/client.py\n",
        encoding="utf-8",
    )
    (root / "environment" / "client.py").write_text(
        '''import urllib.request

def fetch_items(base_url):
    url = base_url + "/items"
    request = urllib.request.Request(url, headers={"Authorization": "token demo"})
    with urllib.request.urlopen(request) as response:
        return response.read()
''',
        encoding="utf-8",
    )
    solve = root / "solution" / "solve.sh"
    write_lf(solve, '''#!/bin/bash
set -e
cat > /app/client.py <<'EOF'
import time
import urllib.request
import urllib.error

def fetch_items(base_url):
    items = []
    cursor = None
    while True:
        url = base_url + "/items" + (("?cursor=" + cursor) if cursor else "")
        request = urllib.request.Request(url, headers={"Authorization": "Bearer demo"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=2) as response:
                    import json
                    payload = json.loads(response.read())
                    items.extend(payload["items"])
                    cursor = payload.get("next")
                    break
            except urllib.error.HTTPError as exc:
                if exc.code != 429:
                    raise
                time.sleep(0.05 * (attempt + 1))
        if not cursor:
            return items
EOF
''')
    solve.chmod(0o755)
    test = '''import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

def test_rest_client():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Authorization") != "Bearer demo":
                self.send_response(401); self.end_headers(); return
            if self.path == "/items":
                body = {"items": [1, 2], "next": "page-2"}
            else:
                body = {"items": [3], "next": None}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())
        def log_message(self, *args):
            pass
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    spec = importlib.util.spec_from_file_location("client", "/app/client.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    actual = module.fetch_items(f"http://127.0.0.1:{server.server_port}")
    server.shutdown()
    assert actual == [1, 2, 3]
'''
    (root / "tests" / "test_outputs.py").write_text(test, encoding="utf-8")
    (root / "tests" / "score_from_junit.py").write_text(
        (Path(__file__).resolve().parents[1] / "verifier_lib" / "score_from_junit.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


def generate_sql(root: Path, number: int, seed: int, level: str, bugs: list[str]) -> None:
    name = f"sql-{number:03d}"
    write_common(
        root, name,
        "Repair /app/query.sql. The result must contain one row per customer with each customer's paid order total and include customers with no paid orders.",
        level, "sql", bugs, seed,
    )
    (root / "environment" / "Dockerfile").write_text(
        "FROM python:3.12-slim\nRUN pip install --no-cache-dir pytest==8.3.5\nWORKDIR /app\nCOPY seed.db /app/seed.db\nCOPY query.sql /app/query.sql\n",
        encoding="utf-8",
    )
    import sqlite3
    db = root / "environment" / "seed.db"
    with sqlite3.connect(db) as connection:
        connection.executescript(
            '''CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER, status TEXT, amount REAL);
INSERT INTO customers VALUES (1, 'Ada'), (2, 'Grace'), (3, 'Linus');
INSERT INTO orders VALUES (1, 1, 'paid', 10.0), (2, 1, 'paid', 15.5), (3, 2, 'open', 99.0);
'''
        )
    (root / "environment" / "query.sql").write_text(
        '''SELECT c.id, c.name, SUM(o.amount) AS total
FROM customers c
JOIN orders o ON o.customer_id = c.id
WHERE o.status = 'paid'
GROUP BY c.id, c.name;
''',
        encoding="utf-8",
    )
    solve = root / "solution" / "solve.sh"
    write_lf(solve, '''#!/bin/bash
set -e
cat > /app/query.sql <<'EOF'
SELECT c.id, c.name, COALESCE(SUM(CASE WHEN o.status = 'paid' THEN o.amount ELSE 0 END), 0) AS total
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name
ORDER BY c.id;
EOF
''')
    solve.chmod(0o755)
    test = '''import sqlite3

def test_sql_repair():
    with sqlite3.connect("/app/seed.db") as db:
        query = open("/app/query.sql", encoding="utf-8").read()
        actual = db.execute(query).fetchall()
        expected = [(1, "Ada", 25.5), (2, "Grace", 0), (3, "Linus", 0)]
        assert actual == expected
'''
    (root / "tests" / "test_outputs.py").write_text(test, encoding="utf-8")
    (root / "tests" / "score_from_junit.py").write_text(
        (Path(__file__).resolve().parents[1] / "verifier_lib" / "score_from_junit.py").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=40)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output", default="tasks")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    root = Path(args.output)
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)

    counts = {"k8s": 14, "rest": 14, "sql": 12}
    if args.count != 40:
        counts = {"k8s": args.count // 3, "rest": args.count // 3, "sql": args.count - 2 * (args.count // 3)}

    for family, count in counts.items():
        bug_pool = {"k8s": K8S_BUGS, "rest": REST_BUGS, "sql": SQL_BUGS}[family]
        for index in range(count):
            level = difficulty(index)
            bugs = rng.sample(bug_pool, k=min(2 if level != "L1" else 1, len(bug_pool)))
            prefix = {"k8s": "k8s", "rest": "rest", "sql": "sql"}[family]
            task_root = root / f"{prefix}-{index + 1:03d}"
            task_root.mkdir()
            seed = args.seed + index
            if family == "k8s":
                generate_k8s(task_root, index + 1, seed, level, bugs)
            elif family == "rest":
                generate_rest(task_root, index + 1, seed, level, bugs)
            else:
                generate_sql(task_root, index + 1, seed, level, bugs)

    manifest = root / "manifest.csv"
    rows = ["name,family,difficulty,bugs"]
    for task in sorted(root.iterdir()):
        toml = (task / "task.toml").read_text(encoding="utf-8")
        family = "k8s" if task.name.startswith("k8s") else "rest" if task.name.startswith("rest") else "sql"
        difficulty_value = next(line.split("=", 1)[1].strip().strip('"') for line in toml.splitlines() if line.startswith("difficulty"))
        bugs = next(line.split("=", 1)[1].strip().strip('"') for line in toml.splitlines() if line.startswith("bugs"))
        rows.append(f"{task.name},{family},{difficulty_value},{bugs}")
    manifest.write_text("\n".join(rows) + "\n", encoding="utf-8")

    print(f"Generated {args.count} Harbor tasks in {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
