output "db_instance_arn" {
  description = "ARN of the private PostgreSQL RDS instance."
  value       = aws_db_instance.this.arn
}

output "db_instance_endpoint" {
  description = "Private connection endpoint for the RDS instance."
  value       = aws_db_instance.this.endpoint
}

output "master_user_secret_arn" {
  description = "Secrets Manager ARN storing the RDS-managed master password."
  value       = try(aws_db_instance.this.master_user_secret[0].secret_arn, null)
}

output "subnet_group_name" {
  description = "Name of the private DB subnet group."
  value       = aws_db_subnet_group.this.name
}
