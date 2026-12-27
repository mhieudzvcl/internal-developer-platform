from pathlib import Path
import sys
import pytest
from fastapi.testclient import TestClient

PORTAL_DIR = Path(__file__).resolve().parents[1]
if str(PORTAL_DIR) not in sys.path:
    sys.path.insert(0, str(PORTAL_DIR))

from devforge.catalog import load_service_catalog
from devforge.models import ScaffoldRequest
from devforge.scaffolder import find_repo_root, list_templates, scaffold_service
from devforge.web import app

client = TestClient(app)


def test_list_templates_returns_go_and_python():
    templates = list_templates()
    ids = {t.id for t in templates}
    assert {"go-rest-api", "python-fastapi"}.issubset(ids)


def test_scaffold_request_validation_rejects_bad_inputs():
    with pytest.raises(ValueError):
        ScaffoldRequest(service_name="Invalid_Name", owner="team-a", cost_center="cc-fin-01")

    with pytest.raises(ValueError):
        ScaffoldRequest(service_name="order-api", owner="team-a", cost_center="bad-cost-center")


@pytest.mark.parametrize("template_name", ["go-rest-api", "python-fastapi"])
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

    for rel_file in result.generated_files:
        text = (out_dir / rel_file).read_text(encoding="utf-8")
        assert "${{ values." not in text, f"Unrendered placeholder left in {rel_file}"
        assert "orders-demo" in (out_dir / "catalog-info.yaml").read_text(encoding="utf-8")


def test_service_catalog_loads_compliant_gitops_services():
    services = load_service_catalog(find_repo_root())
    assert len(services) >= 2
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
    assert len(tpls.json()) == 2

    svcs = client.get("/api/v1/services")
    assert svcs.status_code == 200
    assert len(svcs.json()) >= 2

    scaffold_resp = client.post(
        "/api/v1/scaffold",
        json={
            "service_name": "checkout-api",
            "template": "go-rest-api",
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
    assert (tmp_path / "checkout-api" / "Dockerfile").is_file()

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "devforge_catalog_services_total" in metrics.text
