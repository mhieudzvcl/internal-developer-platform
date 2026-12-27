mock_provider "aws" {}

run "valid_secure_bucket_has_encryption_public_block_and_finops_tags" {
  command = plan

  variables {
    bucket_name = "devforge-payments-prod-bucket"
    owner       = "team-payments"
    cost_center = "cc-fin-01"
    environment = "prod"
  }

  assert {
    condition     = aws_s3_bucket_public_access_block.this.block_public_acls == true
    error_message = "Bucket must block public ACLs by default."
  }

  assert {
    condition     = aws_s3_bucket_public_access_block.this.block_public_policy == true
    error_message = "Bucket must block public policies by default."
  }

  assert {
    condition     = aws_s3_bucket_public_access_block.this.ignore_public_acls == true
    error_message = "Bucket must ignore public ACLs by default."
  }

  assert {
    condition     = aws_s3_bucket_public_access_block.this.restrict_public_buckets == true
    error_message = "Bucket must restrict public buckets by default."
  }

  assert {
    condition     = aws_s3_bucket_versioning.this.versioning_configuration[0].status == "Enabled"
    error_message = "Bucket versioning must be enabled."
  }

  assert {
    condition     = aws_s3_bucket.this.tags["Owner"] == "team-payments"
    error_message = "Owner FinOps tag must be attached."
  }

  assert {
    condition     = aws_s3_bucket.this.tags["CostCenter"] == "cc-fin-01"
    error_message = "CostCenter FinOps tag must be attached."
  }

  assert {
    condition     = aws_s3_bucket.this.tags["Platform"] == "DevForge-IDP"
    error_message = "Platform tag must be set to DevForge-IDP."
  }
}

run "kms_encryption_enables_bucket_key" {
  command = plan

  variables {
    bucket_name = "devforge-kms-prod-bucket"
    owner       = "team-security"
    cost_center = "cc-sec-01"
    kms_key_arn = "arn:aws:kms:ap-southeast-1:123456789012:key/12345678-1234-1234-1234-123456789012"
  }

  assert {
    condition     = one(aws_s3_bucket_server_side_encryption_configuration.this.rule).bucket_key_enabled == true
    error_message = "S3 Bucket Key should be enabled when using KMS."
  }

  assert {
    condition     = one(aws_s3_bucket_server_side_encryption_configuration.this.rule).apply_server_side_encryption_by_default[0].sse_algorithm == "aws:kms"
    error_message = "SSE algorithm should be aws:kms when kms_key_arn is provided."
  }
}

run "reject_missing_cost_center" {
  command = plan

  variables {
    bucket_name = "devforge-bad-bucket"
    owner       = "team-payments"
    cost_center = ""
  }

  expect_failures = [
    var.cost_center
  ]
}

run "reject_invalid_bucket_name" {
  command = plan

  variables {
    bucket_name = "INVALID_BUCKET_NAME"
    owner       = "team-payments"
    cost_center = "cc-fin-01"
  }

  expect_failures = [
    var.bucket_name
  ]
}

run "reject_empty_owner" {
  command = plan

  variables {
    bucket_name = "devforge-no-owner-bucket"
    owner       = " "
    cost_center = "cc-fin-01"
  }

  expect_failures = [
    var.owner
  ]
}
