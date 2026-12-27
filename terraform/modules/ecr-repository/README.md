# Golden Module: `ecr-repository`

Hardened AWS ECR container repository enforcing `IMMUTABLE` image tags, `scan_on_push = true`, encryption at rest (`AES256` or `KMS`), automated lifecycle cleanup, and mandatory FinOps tags.

## Inputs

| Name | Type | Default | Required | Description |
| :--- | :--- | :--- | :---: | :--- |
| `repository_name` | `string` | — | Yes | Lowercase repository name (e.g. `devforge/payment-api`). |
| `owner` | `string` | — | Yes | Owning team identifier. |
| `cost_center` | `string` | — | Yes | FinOps cost center code matching `^cc-[a-z0-9-]+$`. |
| `max_image_count` | `number` | `15` | No | Max tagged images retained (`5..200`). |
| `untagged_expiration_days` | `number` | `7` | No | Days before untagged images expire (`1..30`). |
| `kms_key_arn` | `string` | `null` | No | Optional KMS key ARN. |

## Outputs

| Name | Description |
| :--- | :--- |
| `repository_arn` | ARN of the ECR repository. |
| `repository_url` | Registry URL for `docker push`. |
| `repository_name` | Name of the ECR repository. |
