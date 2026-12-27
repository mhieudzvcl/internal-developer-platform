from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates

from . import __version__
from .catalog import load_service_catalog
from .models import ScaffoldRequest, ScaffoldResult
from .scaffolder import find_repo_root, list_templates, scaffold_service

TEMPLATES_DIR = Path(__file__).parent / "templates"
templates_ui = Jinja2Templates(directory=str(TEMPLATES_DIR))

app = FastAPI(
    title="DevForge IDP Portal",
    version=__version__,
    description="Self-Service Internal Developer Platform Portal & Golden Path Scaffolder",
)

METRICS_STATE: Dict[str, int] = {
    "scaffold_requests_total": 0,
    "catalog_views_total": 0,
}

ACTIVE_GUARDRAILS = [
    {"name": "require-non-root", "mode": "Enforce", "scope": "Pod securityContext.runAsNonRoot=true"},
    {"name": "require-resource-requests-and-limits", "mode": "Enforce", "scope": "CPU & Memory requests/limits"},
    {"name": "disallow-latest-tag", "mode": "Enforce", "scope": "Immutable image tags only"},
    {"name": "require-finops-labels", "mode": "Enforce", "scope": "app.kubernetes.io/owner & cost-center"},
    {"name": "verify-cosign-signature", "mode": "Enforce", "scope": "Keyless OIDC Sigstore attestation"},
    {"name": "mutate-platform-defaults", "mode": "Mutate", "scope": "Auto-inject platform labels & scrape annotations"},
    {"name": "auto-generate-tenant-baseline", "mode": "Generate", "scope": "ResourceQuota + LimitRange + NetworkPolicy"},
]


def _output_dir() -> Path:
    return Path(os.getenv("DEVFORGE_OUTPUT_DIR", str(find_repo_root() / "generated-services"))).resolve()


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "devforge-portal", "version": __version__}


@app.get("/readyz")
def readyz():
    root = find_repo_root()
    return {"status": "ready", "repo_root": str(root)}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    services = load_service_catalog()
    compliant_count = sum(1 for s in services if s.compliant)
    lines = [
        "# HELP devforge_catalog_services_total Number of services registered in GitOps catalog.",
        "# TYPE devforge_catalog_services_total gauge",
        f"devforge_catalog_services_total {len(services)}",
        "# HELP devforge_catalog_services_compliant Number of guardrail-compliant services.",
        "# TYPE devforge_catalog_services_compliant gauge",
        f"devforge_catalog_services_compliant {compliant_count}",
        "# HELP devforge_scaffold_requests_total Total Golden Path scaffolding requests.",
        "# TYPE devforge_scaffold_requests_total counter",
        f"devforge_scaffold_requests_total {METRICS_STATE['scaffold_requests_total']}",
    ]
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4; charset=utf-8")


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    METRICS_STATE["catalog_views_total"] += 1
    root = find_repo_root()
    services = load_service_catalog(root)
    golden_templates = list_templates(root)
    return templates_ui.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "version": __version__,
            "services": services,
            "templates": golden_templates,
            "guardrails": ACTIVE_GUARDRAILS,
        },
    )


@app.get("/api/v1/templates")
def api_templates():
    return [t.model_dump() for t in list_templates()]


@app.get("/api/v1/services")
def api_services():
    METRICS_STATE["catalog_views_total"] += 1
    return [s.model_dump() for s in load_service_catalog()]


@app.post("/api/v1/scaffold", response_model=ScaffoldResult, status_code=201)
def api_scaffold(payload: ScaffoldRequest):
    METRICS_STATE["scaffold_requests_total"] += 1
    try:
        return scaffold_service(payload, _output_dir())
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
