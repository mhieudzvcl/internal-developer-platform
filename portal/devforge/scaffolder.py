from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
from typing import Dict, List, Optional
import urllib.error
import urllib.request
import yaml

from .models import DEFAULT_PORTS, RESOURCE_TIERS, ScaffoldRequest, ScaffoldResult, TemplateSummary

TOKEN_PATTERN = re.compile(r"\$\{\{\s*values\.([a-zA-Z0-9_]+)\s*\}\}")


def find_repo_root(start: Optional[Path] = None) -> Path:
    """Locate the DevForge IDP repository root containing templates/ and gitops/."""
    env_root = os.getenv("DEVFORGE_ROOT")
    if env_root:
        candidate = Path(env_root).resolve()
        if (candidate / "templates").is_dir():
            return candidate

    current = (start or Path(__file__)).resolve()
    for parent in [current, *current.parents]:
        if (parent / "templates").is_dir() and (parent / "charts").is_dir():
            return parent
    raise FileNotFoundError("Could not locate DevForge repository root (missing templates/ or charts/).")


def list_templates(repo_root: Optional[Path] = None) -> List[TemplateSummary]:
    root = repo_root or find_repo_root()
    templates_dir = root / "templates"
    results: List[TemplateSummary] = []

    for tpl_yaml in sorted(templates_dir.glob("*/template.yaml")):
        raw = yaml.safe_load(tpl_yaml.read_text(encoding="utf-8"))
        tpl_id = tpl_yaml.parent.name
        metadata = raw.get("metadata", {})
        results.append(
            TemplateSummary(
                id=tpl_id,
                title=metadata.get("title", tpl_id),
                description=metadata.get("description", ""),
                tags=metadata.get("tags", []),
                default_port=DEFAULT_PORTS.get(tpl_id, 8080),
            )
        )
    return results


def render_text(content: str, context: Dict[str, str]) -> str:
    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in context:
            raise KeyError(f"Missing template placeholder value for: {key}")
        return str(context[key])

    return TOKEN_PATTERN.sub(_replace, content)


def scaffold_service(
    req: ScaffoldRequest,
    output_base_dir: Path,
    repo_root: Optional[Path] = None,
) -> ScaffoldResult:
    """Render a Golden Service template to disk and optionally onboard into GitOps / GitHub."""
    root = repo_root or find_repo_root()
    skeleton_dir = root / "templates" / req.template / "skeleton"
    if not skeleton_dir.is_dir():
        raise FileNotFoundError(f"Template skeleton not found: {skeleton_dir}")

    context: Dict[str, str] = {
        "service_name": req.service_name,
        "owner": req.owner,
        "cost_center": req.cost_center,
        "replicas": str(req.replicas),
        "port": str(req.resolved_port()),
        "github_org": req.github_org,
    }

    target_dir = (output_base_dir / req.service_name).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    generated_files: List[str] = []
    rendered_map: Dict[str, str] = {}

    for src_path in sorted(skeleton_dir.rglob("*")):
        if src_path.is_dir():
            continue
        rel = src_path.relative_to(skeleton_dir)
        dest_path = target_dir / rel
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        raw_text = src_path.read_text(encoding="utf-8")
        rendered = render_text(raw_text, context)

        # Apply selected resource tier to gitops-manifest/values.yaml
        if rel.as_posix() == "gitops-manifest/values.yaml":
            values_data = yaml.safe_load(rendered)
            values_data["resources"] = RESOURCE_TIERS[req.tier]
            rendered = yaml.safe_dump(values_data, sort_keys=False)

        dest_path.write_text(rendered, encoding="utf-8", newline="\n")
        rel_posix = rel.as_posix()
        generated_files.append(rel_posix)
        rendered_map[rel_posix] = rendered

    gitops_values_path: Optional[str] = None
    if req.register_gitops:
        gitops_target = root / "gitops" / "apps" / req.service_name / "values.yaml"
        gitops_target.parent.mkdir(parents=True, exist_ok=True)
        gitops_content = rendered_map.get("gitops-manifest/values.yaml", "")
        gitops_target.write_text(gitops_content, encoding="utf-8", newline="\n")
        gitops_values_path = str(gitops_target.relative_to(root).as_posix())

    github_repo_url: Optional[str] = None
    gitops_pr_url: Optional[str] = None
    if req.publish_github or req.open_gitops_pr:
        token = os.getenv("GITHUB_TOKEN")
        if not token:
            raise RuntimeError(
                "GITHUB_TOKEN environment variable is required when publish_github or open_gitops_pr is enabled"
            )
        if req.publish_github:
            github_repo_url = _publish_repo_via_github_api(
                token=token,
                owner=req.github_org,
                repo_name=req.service_name,
                description=f"{req.service_name} microservice scaffolded by DevForge IDP",
                files=rendered_map,
            )
        if req.open_gitops_pr:
            gitops_pr_url = _open_gitops_onboarding_pr(
                token=token,
                owner=req.github_org,
                gitops_repo=req.gitops_repo,
                service_name=req.service_name,
                service_owner=req.owner,
                cost_center=req.cost_center,
                values_yaml=rendered_map.get("gitops-manifest/values.yaml", ""),
            )

    argocd_base = os.getenv("ARGOCD_BASE_URL", "http://localhost:8443").rstrip("/")
    grafana_base = os.getenv("GRAFANA_BASE_URL", "http://localhost:3000").rstrip("/")

    return ScaffoldResult(
        service_name=req.service_name,
        template=req.template,
        owner=req.owner,
        cost_center=req.cost_center,
        output_dir=str(target_dir),
        generated_files=generated_files,
        gitops_values_path=gitops_values_path,
        github_repo_url=github_repo_url,
        gitops_pr_url=gitops_pr_url,
        argocd_url=f"{argocd_base}/applications/{req.service_name}",
        grafana_url=f"{grafana_base}/d/devforge-golden-service?var-service={req.service_name}",
    )


def _github_request(
    method: str,
    url: str,
    token: str,
    payload: Optional[dict] = None,
) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "DevForge-IDP/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"GitHub API {method} {url} failed ({exc.code}): {body}") from exc


def _publish_repo_via_github_api(
    token: str,
    owner: str,
    repo_name: str,
    description: str,
    files: Dict[str, str],
) -> str:
    repo = _github_request(
        "POST",
        "https://api.github.com/user/repos",
        token,
        {
            "name": repo_name,
            "description": description,
            "private": False,
            "auto_init": False,
        },
    )
    full_name = repo["full_name"]
    for rel_path, content in files.items():
        if rel_path.startswith("gitops-manifest/"):
            continue
        encoded = base64.b64encode(content.encode("utf-8")).decode("ascii")
        _github_request(
            "PUT",
            f"https://api.github.com/repos/{full_name}/contents/{rel_path}",
            token,
            {
                "message": f"Add {rel_path} from DevForge Golden Path",
                "content": encoded,
                "branch": "main",
            },
        )

    # Configure default branch protection on main (best-effort on personal free plans)
    try:
        _github_request(
            "PUT",
            f"https://api.github.com/repos/{full_name}/branches/main/protection",
            token,
            {
                "required_status_checks": None,
                "enforce_admins": False,
                "required_pull_request_reviews": {
                    "dismiss_stale_reviews": True,
                    "required_approving_review_count": 1,
                },
                "restrictions": None,
            },
        )
    except RuntimeError:
        pass

    return repo["html_url"]


def _open_gitops_onboarding_pr(
    token: str,
    owner: str,
    gitops_repo: str,
    service_name: str,
    service_owner: str,
    cost_center: str,
    values_yaml: str,
) -> str:
    base_ref = _github_request(
        "GET",
        f"https://api.github.com/repos/{owner}/{gitops_repo}/git/ref/heads/main",
        token,
    )
    base_sha = base_ref["object"]["sha"]
    branch = f"onboard-{service_name}"

    _github_request(
        "POST",
        f"https://api.github.com/repos/{owner}/{gitops_repo}/git/refs",
        token,
        {"ref": f"refs/heads/{branch}", "sha": base_sha},
    )

    encoded = base64.b64encode(values_yaml.encode("utf-8")).decode("ascii")
    _github_request(
        "PUT",
        f"https://api.github.com/repos/{owner}/{gitops_repo}/contents/gitops/apps/{service_name}/values.yaml",
        token,
        {
            "message": f"Onboard {service_name} to DevForge GitOps",
            "content": encoded,
            "branch": branch,
        },
    )

    pr = _github_request(
        "POST",
        f"https://api.github.com/repos/{owner}/{gitops_repo}/pulls",
        token,
        {
            "title": f"Onboard {service_name} to DevForge GitOps",
            "head": branch,
            "base": "main",
            "body": (
                f"Automated Golden Path onboarding for `{service_name}`.\n\n"
                f"- **Owner:** `{service_owner}`\n"
                f"- **FinOps Cost Center:** `{cost_center}`\n"
                f"- **Target Manifest:** `gitops/apps/{service_name}/values.yaml`"
            ),
        },
    )
    return pr["html_url"]
