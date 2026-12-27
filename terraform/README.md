# DevForge Golden Terraform Modules

Versioned, policy-compliant AWS Terraform modules validated with native `terraform test` (`mock_provider "aws" {}`) and scanned with **Checkov** IaC security checks.

## Modules

| Module | Description | Built-in Guardrails |
| :--- | :--- | :--- |
| [`s3-secure-bucket`](./modules/s3-secure-bucket) | Hardened S3 bucket for service data & artifacts | Block Public Access (all 4 flags), Versioning, AES256/SSE-KMS, TLS-only bucket policy, FinOps tags (`Owner`, `CostCenter`) |
| [`ecr-repository`](./modules/ecr-repository) | Hardened container registry per microservice | `IMMUTABLE` image tags, `scan_on_push = true`, lifecycle retention policy, encryption at rest |
| [`github-oidc-role`](./modules/github-oidc-role) | Least-privilege GitHub Actions OIDC IAM role | Strict `sub` claim scoped to `<org>/<service>:ref:refs/heads/<branch>`, ECR push scoped to exact repository ARN |
| [`rds-private-postgres`](./modules/rds-private-postgres) | Hardened private PostgreSQL 16 database | `publicly_accessible = false`, storage encryption, Secrets Manager password rotation, `rds.force_ssl = 1`, Multi-AZ, backup >= 7d |

## Running Native Compliance Tests & Checkov

```bash
for mod in terraform/modules/*; do
  (cd "$mod" && terraform init -backend=false && terraform validate && terraform test -verbose)
done
checkov -d terraform/modules --framework terraform --compact --quiet
```
