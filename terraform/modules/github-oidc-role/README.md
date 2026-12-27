# Golden Module: `github-oidc-role`

Least-privilege AWS IAM Role for GitHub Actions OIDC (`token.actions.githubusercontent.com`) scoped strictly to a single `<org>/<service>` repository branch and a single ECR repository ARN.

## Inputs

| Name | Type | Default | Required | Description |
| :--- | :--- | :--- | :---: | :--- |
| `github_org` | `string` | — | Yes | GitHub org or user owning the microservice repo. |
| `service_name` | `string` | — | Yes | Microservice repo name (kebab-case). |
| `allowed_branch` | `string` | `"main"` | No | Exact branch allowed to assume the role. |
| `oidc_provider_arn` | `string` | — | Yes | Existing GitHub Actions OIDC provider ARN in AWS IAM. |
| `ecr_repository_arn` | `string` | — | Yes | Exact ECR repository ARN (wildcards rejected). |
| `owner` | `string` | — | Yes | Owning team identifier. |
| `cost_center` | `string` | — | Yes | FinOps cost center code matching `^cc-[a-z0-9-]+$`. |

## Outputs

| Name | Description |
| :--- | :--- |
| `role_arn` | ARN of the scoped IAM role. |
| `role_name` | IAM role name (`devforge-gha-<service_name>`). |
| `allowed_sub_claim` | Exact OIDC `sub` claim permitted by the trust policy. |
