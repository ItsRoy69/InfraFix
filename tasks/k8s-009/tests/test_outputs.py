from pathlib import Path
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
