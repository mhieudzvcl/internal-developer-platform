output "role_arn" {
  description = "ARN of the scoped GitHub Actions OIDC IAM role."
  value       = aws_iam_role.this.arn
}

output "role_name" {
  description = "Name of the IAM role."
  value       = aws_iam_role.this.name
}

output "allowed_sub_claim" {
  description = "Exact GitHub OIDC subject claim allowed to assume this role."
  value       = local.sub_claim
}
