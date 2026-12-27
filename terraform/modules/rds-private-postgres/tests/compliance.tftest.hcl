mock_provider "aws" {}

run "rds_enforces_private_encrypted_multi_az_and_managed_secret" {
  command = plan

  variables {
    identifier             = "devforge-payments-db"
    database_name          = "payments"
    subnet_ids             = ["subnet-01111111111111111", "subnet-02222222222222222"]
    vpc_security_group_ids = ["sg-0123456789abcdef0"]
    owner                  = "team-payments"
    cost_center            = "cc-fin-01"
  }

  assert {
    condition     = aws_db_instance.this.publicly_accessible == false
    error_message = "RDS instance must never be publicly accessible."
  }

  assert {
    condition     = aws_db_instance.this.storage_encrypted == true
    error_message = "RDS storage encryption must be enabled by default."
  }

  assert {
    condition     = aws_db_instance.this.manage_master_user_password == true
    error_message = "RDS must delegate master password rotation to AWS Secrets Manager."
  }

  assert {
    condition     = aws_db_instance.this.deletion_protection == true
    error_message = "Deletion protection must be enabled by default."
  }

  assert {
    condition     = aws_db_instance.this.multi_az == true
    error_message = "Multi-AZ high availability must be enabled by default."
  }

  assert {
    condition     = aws_db_instance.this.tags["CostCenter"] == "cc-fin-01"
    error_message = "CostCenter FinOps tag must be applied."
  }
}

run "reject_predictable_master_username" {
  command = plan

  variables {
    identifier             = "devforge-payments-db"
    database_name          = "payments"
    master_username        = "admin"
    subnet_ids             = ["subnet-01111111111111111", "subnet-02222222222222222"]
    vpc_security_group_ids = ["sg-0123456789abcdef0"]
    owner                  = "team-payments"
    cost_center            = "cc-fin-01"
  }

  expect_failures = [
    var.master_username
  ]
}

run "reject_single_subnet_group" {
  command = plan

  variables {
    identifier             = "devforge-payments-db"
    database_name          = "payments"
    subnet_ids             = ["subnet-01111111111111111"]
    vpc_security_group_ids = ["sg-0123456789abcdef0"]
    owner                  = "team-payments"
    cost_center            = "cc-fin-01"
  }

  expect_failures = [
    var.subnet_ids
  ]
}

run "reject_short_backup_retention" {
  command = plan

  variables {
    identifier              = "devforge-payments-db"
    database_name           = "payments"
    subnet_ids              = ["subnet-01111111111111111", "subnet-02222222222222222"]
    vpc_security_group_ids  = ["sg-0123456789abcdef0"]
    backup_retention_period = 1
    owner                   = "team-payments"
    cost_center             = "cc-fin-01"
  }

  expect_failures = [
    var.backup_retention_period
  ]
}
