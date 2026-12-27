# Golden Module: `s3-secure-bucket`

Hardened AWS S3 bucket enforcing Block Public Access, BucketOwnerEnforced, Versioning, AES256/SSE-KMS encryption, TLS-only transport policy, noncurrent version lifecycle expiration, and mandatory FinOps tags (`Owner`, `CostCenter`).

## Inputs

| Name | Type | Default | Required | Description |
| :--- | :--- | :--- | :---: | :--- |
| `bucket_name` | `string` | — | Yes | Globally unique lowercase kebab-case S3 bucket name (3–63 chars). |
| `owner` | `string` | — | Yes | Owning team identifier (`Owner` tag). |
| `cost_center` | `string` | — | Yes | FinOps cost center code matching `^cc-[a-z0-9-]+$`. |
| `environment` | `string` | `"prod"` | No | Environment (`dev`, `staging`, `prod`). |
| `kms_key_arn` | `string` | `null` | No | Optional KMS key ARN; falls back to `AES256`. |
| `noncurrent_version_expiration_days` | `number` | `90` | No | Days before noncurrent object versions expire (`7..3650`). |
| `force_destroy` | `bool` | `false` | No | Allow destroying non-empty bucket. |

## Outputs

| Name | Description |
| :--- | :--- |
| `bucket_id` | Provisioned S3 bucket name/ID. |
| `bucket_arn` | Provisioned S3 bucket ARN. |
| `bucket_domain_name` | Regional S3 domain name. |
| `applied_tags` | Final tag map applied to the bucket. |
