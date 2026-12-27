variable "bucket_name" {
  description = "Globally unique S3 bucket name in lowercase kebab-case."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", var.bucket_name))
    error_message = "bucket_name must be 3-63 characters long, lowercase alphanumeric or hyphens, starting and ending with an alphanumeric character."
  }
}

variable "owner" {
  description = "Owning team identifier for governance and FinOps showback."
  type        = string

  validation {
    condition     = length(trimspace(var.owner)) >= 2
    error_message = "owner must be a non-empty team identifier (minimum 2 characters)."
  }
}

variable "cost_center" {
  description = "FinOps cost center code (must follow format cc-<department>-<id>, e.g. cc-fin-01)."
  type        = string

  validation {
    condition     = can(regex("^cc-[a-z0-9-]+$", var.cost_center))
    error_message = "cost_center must match pattern ^cc-[a-z0-9-]+$ (e.g. cc-engineering-01)."
  }
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)."
  type        = string
  default     = "prod"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN for SSE-KMS encryption. Uses AES256 when null."
  type        = string
  default     = null
}

variable "noncurrent_version_expiration_days" {
  description = "Number of days after which noncurrent object versions expire."
  type        = number
  default     = 90

  validation {
    condition     = var.noncurrent_version_expiration_days >= 7 && var.noncurrent_version_expiration_days <= 3650
    error_message = "noncurrent_version_expiration_days must be between 7 and 3650."
  }
}

variable "force_destroy" {
  description = "Allow deleting non-empty bucket (recommended false for production)."
  type        = bool
  default     = false
}

variable "extra_tags" {
  description = "Optional additional tags merged with mandatory platform tags."
  type        = map(string)
  default     = {}
}
