#!/usr/bin/env python3
"""Comprehensive offline verification script for DevForge IDP."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
TOKEN_RE = re.compile(r"\$\{\{\s*values\.[a-zA-Z0-9_]+\s*\}\}")


def check_yaml_and_json() -> int:
    errors = 0
    yaml_files = sorted(
        list(REPO_ROOT.rglob("*.yaml")) + list(REPO_ROOT.rglob("*.yml"))
    )
    checked = 0
    for path in yaml_files:
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel.startswith(".venv/") or rel.startswith("charts/golden-service/templates/"):
            continue
        if "/skeleton/" in rel:
            continue
        checked += 1
        try:
            text = path.read_text(encoding="utf-8")
            list(yaml.safe_load_all(text))
        except Exception as exc:
            print(f"[FAIL] Invalid YAML in {rel}: {exc}")
            errors += 1

    json_files = [p for p in sorted(REPO_ROOT.rglob("*.json")) if not p.relative_to(REPO_ROOT).as_posix().startswith(".venv/")]
    for path in json_files:
        rel = path.relative_to(REPO_ROOT).as_posix()
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[FAIL] Invalid JSON in {rel}: {exc}")
            errors += 1

    if errors == 0:
        print(f"[PASS] Validated YAML ({checked} checked) & JSON ({len(json_files)} checked) files cleanly.")
    return errors


def check_terraform_structure() -> int:
    errors = 0
    expected_modules = [
        "s3-secure-bucket",
        "ecr-repository",
        "github-oidc-role",
        "rds-private-postgres",
    ]
    for mod in expected_modules:
        mod_dir = REPO_ROOT / "terraform" / "modules" / mod
        for fname in ["main.tf", "variables.tf", "outputs.tf", "versions.tf", "README.md", "tests/compliance.tftest.hcl"]:
            fpath = mod_dir / fname
            if not fpath.is_file():
                print(f"[FAIL] Missing Terraform file: {fpath.relative_to(REPO_ROOT)}")
                errors += 1
    if errors == 0:
        print(f"[PASS] All {len(expected_modules)} Golden Terraform modules + READMEs + compliance.tftest.hcl verified.")
    return errors


def check_scaffolding_end_to_end() -> int:
    sys.path.insert(0, str(REPO_ROOT / "portal"))
    from devforge.catalog import load_service_catalog
    from devforge.models import ScaffoldRequest
    from devforge.scaffolder import list_templates, scaffold_service

    templates = list_templates(REPO_ROOT)
    assert len(templates) == 3, f"Expected 3 templates, found {len(templates)}"

    services = load_service_catalog(REPO_ROOT)
    assert len(services) >= 3, f"Expected >=3 onboarded services, found {len(services)}"
    for svc in services:
        assert svc.compliant, f"Onboarded service {svc.service_name} non-compliant: {svc.compliance_issues}"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for tpl, name in [
            ("go-rest-api", "verify-go-api"),
            ("python-fastapi", "verify-py-api"),
            ("go-worker", "verify-go-worker"),
        ]:
            req = ScaffoldRequest(
                service_name=name,
                template=tpl,
                owner="team-platform",
                cost_center="cc-platform-01",
                replicas=2,
                tier="medium",
            )
            res = scaffold_service(req, tmp_path, repo_root=REPO_ROOT)
            out_dir = Path(res.output_dir)
            for rel_file in res.generated_files:
                content = (out_dir / rel_file).read_text(encoding="utf-8")
                if TOKEN_RE.search(content):
                    print(f"[FAIL] Unrendered placeholder in {tpl}/{rel_file}")
                    return 1
                if rel_file.endswith((".yaml", ".yml")):
                    list(yaml.safe_load_all(content))

    print("[PASS] End-to-end Golden Path scaffolding (Go API + Python FastAPI + Go Worker) & Service Catalog verified.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-portal-tests", action="store_true")
    args = parser.parse_args()

    errors = 0
    errors += check_yaml_and_json()
    errors += check_terraform_structure()

    if not args.skip_portal_tests:
        errors += check_scaffolding_end_to_end()
        res = subprocess.run(
            [sys.executable, "-m", "pytest", "portal/tests", "-v"],
            cwd=REPO_ROOT,
            check=False,
        )
        if res.returncode != 0:
            errors += 1

    if errors:
        print(f"\nVerification FAILED with {errors} error(s).")
        return 1
    print("\nAll DevForge IDP checks PASSED 100%.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
