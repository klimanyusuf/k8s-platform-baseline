"""Renders the chart with the real helm binary and checks the guardrails. Skips if helm is not installed."""
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

CHART = Path(__file__).resolve().parent.parent / "charts" / "app"
HELM = shutil.which("helm")
pytestmark = pytest.mark.skipif(HELM is None, reason="helm not installed")


def render(*set_args: str) -> list[dict]:
    cmd = [HELM, "template", "demo", str(CHART)]
    for s in set_args:
        cmd += ["--set", s]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    return [d for d in yaml.safe_load_all(out) if d]


def kind(docs, k):
    return [d for d in docs if d["kind"] == k]


def test_lint_passes():
    subprocess.run([HELM, "lint", str(CHART)], capture_output=True, text=True, check=True)


def test_pods_run_non_root_with_readonly_fs_and_dropped_caps():
    dep = kind(render(), "Deployment")[0]
    pod = dep["spec"]["template"]["spec"]
    assert pod["securityContext"]["runAsNonRoot"] is True
    c = pod["containers"][0]
    assert c["securityContext"]["readOnlyRootFilesystem"] is True
    assert c["securityContext"]["allowPrivilegeEscalation"] is False
    assert c["securityContext"]["capabilities"]["drop"] == ["ALL"]


def test_every_container_has_requests_and_limits():
    c = kind(render(), "Deployment")[0]["spec"]["template"]["spec"]["containers"][0]
    assert c["resources"]["requests"] and c["resources"]["limits"]


def test_rolling_update_never_drops_below_capacity():
    s = kind(render(), "Deployment")[0]["spec"]["strategy"]["rollingUpdate"]
    assert s["maxUnavailable"] == 0


def test_hpa_replaces_fixed_replicas_when_enabled():
    docs = render()
    assert kind(docs, "HorizontalPodAutoscaler")
    assert "replicas" not in kind(docs, "Deployment")[0]["spec"]


def test_pdb_present_with_min_available():
    pdb = kind(render(), "PodDisruptionBudget")[0]
    assert pdb["spec"]["minAvailable"] == 2


def test_hpa_can_be_disabled_and_fixed_replicas_used():
    docs = render("autoscaling.enabled=false", "replicaCount=4")
    assert not kind(docs, "HorizontalPodAutoscaler")
    assert kind(docs, "Deployment")[0]["spec"]["replicas"] == 4
