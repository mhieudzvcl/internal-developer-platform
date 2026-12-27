terraform {
  required_version = ">= 1.7.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.40.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

variable "aws_region" {
  type    = string
  default = "ap-southeast-1"
}

variable "aws_account_id" {
  type    = string
  default = "123456789012"
}

variable "github_org" {
  type    = string
  default = "mhieudzvcl"
}

module "payment_artifacts_bucket" {
  source = "../../modules/s3-secure-bucket"

  bucket_name = "devforge-payment-api-artifacts-prod"
  owner       = "team-payments"
  cost_center = "cc-fin-01"
  environment = "prod"
}

module "payment_ecr" {
  source = "../../modules/ecr-repository"

  repository_name = "devforge/payment-api"
  owner           = "team-payments"
  cost_center     = "cc-fin-01"
  max_image_count = 20
}

module "payment_github_oidc" {
  source = "../../modules/github-oidc-role"

  github_org         = var.github_org
  service_name       = "payment-api"
  allowed_branch     = "main"
  oidc_provider_arn  = "arn:aws:iam::${var.aws_account_id}:oidc-provider/token.actions.githubusercontent.com"
  ecr_repository_arn = module.payment_ecr.repository_arn
  owner              = "team-payments"
  cost_center        = "cc-fin-01"
}

module "payment_postgres" {
  source = "../../modules/rds-private-postgres"

  identifier             = "devforge-payment-api-prod"
  database_name          = "payments"
  subnet_ids             = ["subnet-01111111111111111", "subnet-02222222222222222"]
  vpc_security_group_ids = ["sg-0123456789abcdef0"]
  owner                  = "team-payments"
  cost_center            = "cc-fin-01"
  environment            = "prod"
}
