mock_provider "aws" {}

run "ecr_defaults_to_immutable_and_scan_on_push" {
  command = plan

  variables {
    repository_name = "devforge/payment-api"
    owner           = "team-payments"
    cost_center     = "cc-fin-01"
  }

  assert {
    condition     = aws_ecr_repository.this.image_tag_mutability == "IMMUTABLE"
    error_message = "ECR repository must enforce IMMUTABLE image tags."
  }

  assert {
    condition     = aws_ecr_repository.this.image_scanning_configuration[0].scan_on_push == true
    error_message = "ECR repository must enable scan_on_push."
  }

  assert {
    condition     = aws_ecr_repository.this.tags["CostCenter"] == "cc-fin-01"
    error_message = "CostCenter tag must be present on ECR repository."
  }

  assert {
    condition     = strcontains(aws_ecr_lifecycle_policy.this.policy, "\"countNumber\":15")
    error_message = "Default lifecycle policy must retain 15 images."
  }
}

run "reject_invalid_cost_center" {
  command = plan

  variables {
    repository_name = "devforge/payment-api"
    owner           = "team-payments"
    cost_center     = "invalid-cc"
  }

  expect_failures = [
    var.cost_center
  ]
}

run "reject_out_of_bounds_image_count" {
  command = plan

  variables {
    repository_name = "devforge/payment-api"
    owner           = "team-payments"
    cost_center     = "cc-fin-01"
    max_image_count = 1
  }

  expect_failures = [
    var.max_image_count
  ]
}
