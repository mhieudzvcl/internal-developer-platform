#!/usr/bin/env python3
"""Timed end-to-end 'Zero to Production in < 5 Minutes' Golden Path demonstration."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import time

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "portal"))

from fastapi.testclient import TestClient  # noqa: E402
from devforge.catalog import evaluate_values_file  # noqa: E402
from devforge.web import app  # noqa: E402


def main() -> int:
    started = time.perf_counter()
    print("=" * 72)
    print("DevForge IDP — Timed 'Zero to Production' Golden Path Demo")
    print("=" * 72)

    client = TestClient(app)

    # 1. Verify Portal health and available Golden Templates
    health = client.get("/healthz")
    assert health.status_code == 200
    templates = client.get("/api/v1/templates").json()
    print(f"[1/4] Portal healthy | Available Golden Templates: {[t['id'] for t in templates]}")

    # 2. Scaffold a brand-new microservice via the Portal REST API
    with tempfile.TemporaryDirectory() as tmp:
        import os

        os.environ["DEVFORGE_OUTPUT_DIR"] = tmp
        resp = client.post(
            "/api/v1/scaffold",
            json={
                "service_name": "payment-demo-api",
                "template": "go-rest-api",
                "owner": "team-payments",
                "cost_center": "cc-fin-01",
                "replicas": 2,
                "tier": "medium",
                "register_gitops": False,
            },
        )
        assert resp.status_code == 201, resp.text
        result = resp.json()
        print(
            f"[2/4] Scaffolded '{result['service_name']}' ({len(result['generated_files'])} files) "
            f"-> ArgoCD: {result['argocd_url']}"
        )

        # 3. Validate the generated GitOps manifest against platform guardrails
        values_path = Path(result["output_dir"]) / "gitops-manifest" / "values.yaml"
        evaluated = evaluate_values_file(values_path, REPO_ROOT)
        assert evaluated.compliant, f"Compliance failed: {evaluated.compliance_issues}"
        print(
            f"[3/4] Guardrail Compliance PASS | owner={evaluated.owner} "
            f"cost_center={evaluated.cost_center} tag={evaluated.image_tag} "
            f"serviceMonitor={evaluated.service_monitor_enabled}"
        )

        # 4. Verify Portal Prometheus metrics reflect the scaffolded service
        metrics_resp = client.get("/metrics")
        assert metrics_resp.status_code == 200
        assert "devforge_scaffold_requests_total" in metrics_resp.text
        print(f"[4/4] Observability wired | Grafana: {result['grafana_url']}")

    elapsed = time.perf_counter() - started
    print("-" * 72)
    print(f"COMPLETED IN {elapsed:.3f}s (Target: < 300s | Manual Ticket-Ops Baseline: 3-5 days)")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
