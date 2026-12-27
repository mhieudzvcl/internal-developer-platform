mock_provider "aws" {}

run "oidc_role_is_strictly_scoped_to_service_and_branch" {
  command = plan

  variables {
    github_org         = "mhieudzvcl"
    service_name       = "payment-api"
    allowed_branch     = "main"
    oidc_provider_arn  = "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
    ecr_repository_arn = "arn:aws:ecr:ap-southeast-1:123456789012:repository/devforge/payment-api"
    owner              = "team-payments"
    cost_center        = "cc-fin-01"
  }

  assert {
    condition     = aws_iam_role.this.name == "devforge-gha-payment-api"
    error_message = "Role name must follow devforge-gha-<service_name> convention."
  }

  assert {
    condition     = strcontains(aws_iam_role.this.assume_role_policy, "repo:mhieudzvcl/payment-api:ref:refs/heads/main")
    error_message = "Trust policy must restrict OIDC sub claim to exact repo and branch."
  }

  assert {
    condition     = strcontains(aws_iam_role_policy.ecr_push.policy, "arn:aws:ecr:ap-southeast-1:123456789012:repository/devforge/payment-api")
    error_message = "ECR push policy must be scoped strictly to the service repository ARN."
  }

  assert {
    condition     = aws_iam_role.this.tags["CostCenter"] == "cc-fin-01"
    error_message = "CostCenter FinOps tag must be applied."
  }
}

run "reject_wildcard_ecr_arn" {
  command = plan

  variables {
    github_org         = "mhieudzvcl"
    service_name       = "payment-api"
    oidc_provider_arn  = "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
    ecr_repository_arn = "*"
    owner              = "team-payments"
    cost_center        = "cc-fin-01"
  }

  expect_failures = [
    var.ecr_repository_arn
  ]
}
