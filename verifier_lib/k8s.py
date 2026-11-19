from pathlib import Path
from typing import Iterable

import yaml


def load_documents(paths: Iterable[Path | str]) -> list[dict]:
    documents = []
    for path in map(Path, paths):
        if not path.exists():
            continue
        with path.open("r", encoding="utf-8") as stream:
            documents.extend(doc for doc in yaml.safe_load_all(stream) if doc)
    return documents


def check_k8s(docs: list[dict], original: list[dict] | None = None) -> list[str]:
    violations = []
    workloads = [
        doc for doc in docs
        if doc.get("kind") in {"Deployment", "StatefulSet", "DaemonSet"}
    ]
    pods = []
    for workload in workloads:
        template = workload.get("spec", {}).get("template", {})
        pods.append(template)

    for doc in docs:
        if doc.get("kind") != "Service":
            continue
        spec = doc.get("spec", {}) or {}
        selector = spec.get("selector", {})
        matching_pods = [
            pod for pod in pods
            if isinstance(pod.get("metadata", {}).get("labels", {}), dict)
            and all(pod["metadata"]["labels"].get(key) == value for key, value in selector.items())
        ]
        if not matching_pods:
            violations.append(f"Service {doc['metadata']['name']} selector matches no workload")

        ports = spec.get("ports", []) or []
        for port in ports:
            target = port.get("targetPort")
            container_ports = {
                container_port.get("containerPort")
                for pod in matching_pods
                for container in pod.get("spec", {}).get("containers", [])
                for container_port in container.get("ports", []) or []
            }
            if isinstance(target, int) and target not in container_ports:
                violations.append(f"Service {doc['metadata']['name']} targetPort {target} is not declared")

    for doc in docs:
        for kind in ("ConfigMap", "Secret", "PersistentVolumeClaim"):
            pass

    if original is not None:
        original_ids = {(doc.get("apiVersion"), doc.get("kind"), doc.get("metadata", {}).get("name")) for doc in original}
        repaired_ids = {(doc.get("apiVersion"), doc.get("kind"), doc.get("metadata", {}).get("name")) for doc in docs}
        deleted = original_ids - repaired_ids
        if deleted:
            violations.append(f"intent-preservation deleted resources: {sorted(deleted)}")

    return violations
