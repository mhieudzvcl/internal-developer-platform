from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List, Optional

from .catalog import load_service_catalog
from .models import ScaffoldRequest
from .scaffolder import find_repo_root, list_templates, scaffold_service


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devforge",
        description="DevForge IDP Self-Service CLI — Scaffold Golden Path microservices in seconds.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    create_cmd = sub.add_parser("create-service", help="Scaffold a new microservice from a Golden Template")
    create_cmd.add_argument("--name", required=True, help="Service name in kebab-case (e.g. order-api)")
    create_cmd.add_argument(
        "--template",
        choices=["go-rest-api", "python-fastapi", "go-worker"],
        default="go-rest-api",
        help="Golden Path template",
    )
    create_cmd.add_argument("--owner", default="team-core", help="Owning team")
    create_cmd.add_argument("--cost-center", default="cc-engineering-01", help="FinOps cost center code")
    create_cmd.add_argument("--replicas", type=int, default=2, help="Initial replica count")
    create_cmd.add_argument("--port", type=int, default=None, help="HTTP port override")
    create_cmd.add_argument("--tier", choices=["small", "medium", "large"], default="small")
    create_cmd.add_argument("--github-org", default="mhieudzvcl", help="GitHub org/user")
    create_cmd.add_argument("--output", default="./generated-services", help="Output directory")
    create_cmd.add_argument(
        "--register-gitops",
        action="store_true",
        help="Also write values.yaml into gitops/apps/<name>/",
    )
    create_cmd.add_argument(
        "--publish-github",
        action="store_true",
        help="Create GitHub repository and protect main via GITHUB_TOKEN",
    )
    create_cmd.add_argument(
        "--open-gitops-pr",
        action="store_true",
        help="Open GitOps onboarding Pull Request via GITHUB_TOKEN",
    )

    sub.add_parser("list-templates", help="List available Golden Service templates")
    sub.add_parser("list-services", help="List onboarded services from gitops/apps and check compliance")

    val_cmd = sub.add_parser("validate-service", help="Validate a service values.yaml against DevForge guardrails")
    val_cmd.add_argument("values_file", help="Path to a service values.yaml file")

    serve_cmd = sub.add_parser("serve", help="Start the DevForge Self-Service Web Portal")
    serve_cmd.add_argument("--host", default="127.0.0.1")
    serve_cmd.add_argument("--port", type=int, default=8000)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = find_repo_root()

    if args.command == "list-templates":
        templates = [t.model_dump() for t in list_templates(root)]
        print(json.dumps(templates, indent=2))
        return 0

    if args.command == "list-services":
        services = load_service_catalog(root)
        print(json.dumps([s.model_dump() for s in services], indent=2))
        non_compliant = [s for s in services if not s.compliant]
        return 1 if non_compliant else 0

    if args.command == "create-service":
        req = ScaffoldRequest(
            service_name=args.name,
            template=args.template,
            owner=args.owner,
            cost_center=args.cost_center,
            replicas=args.replicas,
            port=args.port,
            tier=args.tier,
            github_org=args.github_org,
            register_gitops=args.register_gitops,
            publish_github=args.publish_github,
            open_gitops_pr=args.open_gitops_pr,
        )
        result = scaffold_service(req, Path(args.output), repo_root=root)
        print(json.dumps(result.model_dump(), indent=2))
        return 0

    if args.command == "validate-service":
        from .catalog import evaluate_values_file

        svc = evaluate_values_file(Path(args.values_file), root)
        print(json.dumps(svc.model_dump(), indent=2))
        return 0 if svc.compliant else 1

    if args.command == "serve":
        import uvicorn

        uvicorn.run("devforge.web:app", host=args.host, port=args.port, reload=False)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
