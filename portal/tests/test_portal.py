from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient

PORTAL_DIR = Path(__file__).resolve().parents[1]
if str(PORTAL_DIR) not in sys.path:
    sys.path.insert(0, str(PORTAL_DIR))

from devforge import scaffolder
from devforge.catalog import evaluate_values_file, load_service_catalog
from devforge.models import ScaffoldRequest
from devforge.scaffolder import find_repo_root, list_templates, scaffold_service
from devforge.web import app

client = TestClient(app)


def test_list_templates_returns_all_three_golden_templates():
    templates = list_templates()
    ids = {t.id for t in templates}
    assert {"go-rest-api", "python-fastapi", "go-worker"}.issubset(ids)


def test_scaffold_request_validation_rejects_bad_inputs():
    with pytest.raises(ValueError):
        ScaffoldRequest(service_name="Invalid_Name", owner="team-a", cost_center="cc-fin-01")

    with pytest.raises(ValueError):
        ScaffoldRequest(service_name="order-api", owner="team-a", cost_center="bad-cost-center")


@pytest.mark.parametrize("template_name", ["go-rest-api", "python-fastapi", "go-worker"])
def test_scaffold_renders_all_placeholders(tmp_path: Path, template_name: str):
    req = ScaffoldRequest(
        service_name="orders-demo",
        template=template_name,
        owner="team-orders",
        cost_center="cc-commerce-01",
        replicas=3,
        tier="medium",
    )
    result = scaffold_service(req, tmp_path)
    out_dir = Path(result.output_dir)

    assert out_dir.is_dir()
    assert ".github/workflows/ci.yml" in result.generated_files
    assert "Dockerfile" in result.generated_files
    assert "catalog-info.yaml" in result.generated_files
    assert "gitops-manifest/values.yaml" in result.generated_files
    assert result.argocd_url.endswith("/applications/orders-demo")
    assert "var-service=orders-demo" in result.grafana_url

    for rel_file in result.generated_files:
        text = (out_dir / rel_file).read_text(encoding="utf-8")
        assert "${{ values." not in text, f"Unrendered placeholder left in {rel_file}"

    # Verify generated GitOps manifest itself passes compliance checks
    evaluated = evaluate_values_file(out_dir / "gitops-manifest" / "values.yaml", find_repo_root())
    assert evaluated.compliant, f"Scaffolded manifest failed compliance: {evaluated.compliance_issues}"


def test_github_publish_and_gitops_pr_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_test_token_12345")
    calls = []

    def fake_github_request(method: str, url: str, token: str, payload=None):
        calls.append((method, url))
        if method == "POST" and url.endswith("/user/repos"):
            return {
                "full_name": "mhieudzvcl/ledger-api",
                "html_url": "https://github.com/mhieudzvcl/ledger-api",
            }
        if method == "GET" and url.endswith("/git/ref/heads/main"):
            return {"object": {"sha": "abc123def456"}}
        if method == "POST" and url.endswith("/pulls"):
            return {"html_url": "https://github.com/mhieudzvcl/internal-developer-platform/pull/42"}
        return {}

    monkeypatch.setattr(scaffolder, "_github_request", fake_github_request)

    req = ScaffoldRequest(
        service_name="ledger-api",
        template="go-rest-api",
        owner="team-ledger",
        cost_center="cc-fin-09",
        publish_github=True,
        open_gitops_pr=True,
    )
    res = scaffold_service(req, tmp_path)

    assert res.github_repo_url == "https://github.com/mhieudzvcl/ledger-api"
    assert res.gitops_pr_url == "https://github.com/mhieudzvcl/internal-developer-platform/pull/42"
    assert any(m == "PUT" and "/branches/main/protection" in u for m, u in calls)
    assert any(m == "POST" and "/pulls" in u for m, u in calls)


def test_service_catalog_loads_compliant_gitops_services():
    services = load_service_catalog(find_repo_root())
    assert len(services) >= 3
    for svc in services:
        assert svc.compliant, f"Service {svc.service_name} failed compliance: {svc.compliance_issues}"
        assert svc.service_monitor_enabled is True


def test_web_portal_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DEVFORGE_OUTPUT_DIR", str(tmp_path))

    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200

    home = client.get("/")
    assert home.status_code == 200
    assert "DevForge" in home.text

    tpls = client.get("/api/v1/templates")
    assert tpls.status_code == 200
    assert len(tpls.json()) == 3

    svcs = client.get("/api/v1/services")
    assert svcs.status_code == 200
    assert len(svcs.json()) >= 3

    scaffold_resp = client.post(
        "/api/v1/scaffold",
        json={
            "service_name": "checkout-api",
            "template": "go-worker",
            "owner": "team-checkout",
            "cost_center": "cc-fin-03",
            "replicas": 2,
            "tier": "small",
            "register_gitops": False,
        },
    )
    assert scaffold_resp.status_code == 201
    data = scaffold_resp.json()
    assert data["service_name"] == "checkout-api"
    assert data["argocd_url"].endswith("/applications/checkout-api")
    assert (tmp_path / "checkout-api" / "Dockerfile").is_file()

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "devforge_catalog_services_total" in metrics.text
