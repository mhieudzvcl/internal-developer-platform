from __future__ import annotations

from pathlib import Path
from typing import List, Optional
import yaml

from .models import COST_CENTER_RE, CatalogService
from .scaffolder import find_repo_root


def evaluate_values_file(values_file: Path, repo_root: Optional[Path] = None) -> CatalogService:
    """Parse a single service values.yaml file and evaluate DevForge guardrail compliance."""
    resolved = values_file.resolve()
    root = (repo_root or find_repo_root()).resolve()
    raw = yaml.safe_load(resolved.read_text(encoding="utf-8")) or {}

    service_name = raw.get("serviceName") or resolved.parent.name
    metadata = raw.get("metadata") or {}
    owner = str(metadata.get("owner", ""))
    cost_center = str(metadata.get("costCenter", ""))
    image = raw.get("image") or {}
    image_repo = str(image.get("repository", ""))
    image_tag = str(image.get("tag", ""))
    resources = raw.get("resources") or {}
    requests = resources.get("requests") or {}
    limits = resources.get("limits") or {}
    ingress = raw.get("ingress") or {}
    monitoring = (raw.get("monitoring") or {}).get("serviceMonitor") or {}

    issues: List[str] = []
    if not owner:
        issues.append("Missing metadata.owner FinOps label")
    if not COST_CENTER_RE.match(cost_center):
        issues.append("Invalid or missing metadata.costCenter (expected cc-*)")
    if not image_tag or image_tag == "latest":
        issues.append("Image tag must be immutable (':latest' forbidden)")
    if not requests.get("cpu") or not requests.get("memory"):
        issues.append("Missing resources.requests (cpu/memory)")
    if not limits.get("cpu") or not limits.get("memory"):
        issues.append("Missing resources.limits (cpu/memory)")

    try:
        rel_path = resolved.relative_to(root).as_posix()
    except ValueError:
        rel_path = resolved.as_posix()

    return CatalogService(
        service_name=service_name,
        language=str(raw.get("language", "unknown")),
        owner=owner or "unassigned",
        cost_center=cost_center or "missing",
        replicas=int(raw.get("replicaCount", 1)),
        image_repository=image_repo,
        image_tag=image_tag,
        ingress_host=ingress.get("host") if ingress.get("enabled") else None,
        service_monitor_enabled=bool(monitoring.get("enabled", False)),
        compliant=len(issues) == 0,
        compliance_issues=issues,
        values_path=rel_path,
    )


def load_service_catalog(repo_root: Optional[Path] = None) -> List[CatalogService]:
    """Read all onboarded services under gitops/apps/*/values.yaml and evaluate guardrail compliance."""
    root = repo_root or find_repo_root()
    apps_dir = root / "gitops" / "apps"
    if not apps_dir.is_dir():
        return []

    return [
        evaluate_values_file(values_file, root)
        for values_file in sorted(apps_dir.glob("*/values.yaml"))
    ]
