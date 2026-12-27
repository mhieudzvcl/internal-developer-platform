from __future__ import annotations

import re
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

SERVICE_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,61}[a-z0-9]$")
COST_CENTER_RE = re.compile(r"^cc-[a-z0-9-]+$")
GITHUB_ORG_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9-]{0,38}$")

RESOURCE_TIERS: Dict[str, Dict[str, Dict[str, str]]] = {
    "small": {
        "requests": {"cpu": "100m", "memory": "128Mi"},
        "limits": {"cpu": "300m", "memory": "256Mi"},
    },
    "medium": {
        "requests": {"cpu": "250m", "memory": "256Mi"},
        "limits": {"cpu": "500m", "memory": "512Mi"},
    },
    "large": {
        "requests": {"cpu": "500m", "memory": "512Mi"},
        "limits": {"cpu": "1000m", "memory": "1Gi"},
    },
}

DEFAULT_PORTS: Dict[str, int] = {
    "go-rest-api": 8080,
    "python-fastapi": 8000,
    "go-worker": 9090,
}


class ScaffoldRequest(BaseModel):
    service_name: str = Field(..., description="Unique microservice name in kebab-case")
    template: Literal["go-rest-api", "python-fastapi", "go-worker"] = Field(
        default="go-rest-api", description="Golden Path template identifier"
    )
    owner: str = Field(default="team-core", min_length=2, max_length=64)
    cost_center: str = Field(default="cc-engineering-01")
    replicas: int = Field(default=2, ge=1, le=20)
    port: Optional[int] = Field(default=None, ge=1024, le=65535)
    tier: Literal["small", "medium", "large"] = Field(default="small")
    github_org: str = Field(default="mhieudzvcl")
    gitops_repo: str = Field(default="internal-developer-platform")
    register_gitops: bool = Field(
        default=False,
        description="Write gitops/apps/<service_name>/values.yaml into the local GitOps directory",
    )
    publish_github: bool = Field(
        default=False,
        description="Create a GitHub repository, protect main, and push scaffolded files via GitHub API",
    )
    open_gitops_pr: bool = Field(
        default=False,
        description="Open a GitHub Pull Request registering gitops/apps/<service_name>/values.yaml",
    )

    @field_validator("service_name")
    @classmethod
    def validate_service_name(cls, v: str) -> str:
        val = v.strip().lower()
        if not SERVICE_NAME_RE.match(val):
            raise ValueError(
                "service_name must be 3-63 chars, lowercase kebab-case starting with a letter (e.g. order-api)"
            )
        return val

    @field_validator("cost_center")
    @classmethod
    def validate_cost_center(cls, v: str) -> str:
        val = v.strip().lower()
        if not COST_CENTER_RE.match(val):
            raise ValueError(
                "cost_center must match pattern ^cc-[a-z0-9-]+$ (e.g. cc-fin-01)"
            )
        return val

    @field_validator("owner")
    @classmethod
    def validate_owner(cls, v: str) -> str:
        val = v.strip()
        if len(val) < 2:
            raise ValueError("owner must be at least 2 characters")
        return val

    @field_validator("github_org")
    @classmethod
    def validate_github_org(cls, v: str) -> str:
        val = v.strip()
        if not GITHUB_ORG_RE.match(val):
            raise ValueError("github_org must be a valid GitHub username or organization")
        return val

    def resolved_port(self) -> int:
        return self.port if self.port is not None else DEFAULT_PORTS[self.template]


class ScaffoldResult(BaseModel):
    service_name: str
    template: str
    owner: str
    cost_center: str
    output_dir: str
    generated_files: List[str]
    gitops_values_path: Optional[str] = None
    github_repo_url: Optional[str] = None
    gitops_pr_url: Optional[str] = None
    argocd_url: str
    grafana_url: str


class CatalogService(BaseModel):
    service_name: str
    language: str
    owner: str
    cost_center: str
    replicas: int
    image_repository: str
    image_tag: str
    ingress_host: Optional[str] = None
    service_monitor_enabled: bool = False
    compliant: bool = True
    compliance_issues: List[str] = Field(default_factory=list)
    values_path: str


class TemplateSummary(BaseModel):
    id: str
    title: str
    description: str
    tags: List[str]
    default_port: int
