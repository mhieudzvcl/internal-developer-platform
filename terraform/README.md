# DevForge Golden Terraform Modules

Versioned, policy-compliant AWS Terraform modules validated with native `terraform test` (`mock_provider "aws" {}`).

## Modules

| Module | Description | Built-in Guardrails |
| :--- | :--- | :--- |
| [`s3-secure-bucket`](./modules/s3-secure-bucket) | Hardened S3 bucket for service data & artifacts | Block Public Access (all 4 flags), Versioning, AES256/SSE-KMS, TLS-only bucket policy, FinOps tags (`Owner`, `CostCenter`) |
| [`ecr-repository`](./modules/ecr-repository) | Hardened container registry per microservice | `IMMUTABLE` image tags, `scan_on_push = true`, lifecycle retention policy, encryption at rest |
| [`github-oidc-role`](./modules/github-oidc-role) | Least-privilege GitHub Actions OIDC IAM role | Strict `sub` claim scoped to `<org>/<service>:ref:refs/heads/<branch>`, ECR push scoped to exact repository ARN |

## Running Native Compliance Tests

```bash
cd terraform/modules/s3-secure-bucket && terraform init -backend=false && terraform test
cd terraform/modules/ecr-repository && terraform init -backend=false && terraform test
cd terraform/modules/github-oidc-role && terraform init -backend=false && terraform test
```
