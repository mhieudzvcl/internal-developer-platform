# Golden Module: `rds-private-postgres`

Hardened private AWS RDS PostgreSQL 16 instance enforcing `publicly_accessible = false`, KMS/AES storage encryption, AWS Secrets Manager password management, TLS-only connections (`rds.force_ssl = 1`), Multi-AZ HA, deletion protection, CloudWatch audit logs, Performance Insights, and mandatory FinOps tags.

## Inputs

| Name | Type | Default | Required | Description |
| :--- | :--- | :--- | :---: | :--- |
| `identifier` | `string` | — | Yes | Lowercase kebab-case RDS identifier. |
| `database_name` | `string` | — | Yes | Initial logical PostgreSQL database name. |
| `subnet_ids` | `list(string)` | — | Yes | Minimum 2 private subnet IDs across AZs. |
| `vpc_security_group_ids` | `list(string)` | — | Yes | Security group IDs restricting DB ingress. |
| `owner` | `string` | — | Yes | Owning team identifier. |
| `cost_center` | `string` | — | Yes | FinOps cost center code matching `^cc-[a-z0-9-]+$`. |
| `backup_retention_period` | `number` | `14` | No | Automated backup retention days (`7..35`). |
| `multi_az` | `bool` | `true` | No | Enable Multi-AZ high availability. |
| `deletion_protection` | `bool` | `true` | No | Prevent accidental deletion. |

## Outputs

| Name | Description |
| :--- | :--- |
| `db_instance_arn` | ARN of the RDS instance. |
| `db_instance_endpoint` | Private DNS endpoint (`host:port`). |
| `master_user_secret_arn` | Secrets Manager ARN for the managed master password. |
| `subnet_group_name` | Provisioned DB subnet group name. |
