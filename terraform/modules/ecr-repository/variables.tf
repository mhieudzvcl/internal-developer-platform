variable "repository_name" {
  description = "ECR repository name in lowercase kebab-case or slash-separated path."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9/_-]{1,254}[a-z0-9]$", var.repository_name))
    error_message = "repository_name must be lowercase alphanumeric with optional '/', '-', or '_'."
  }
}

variable "owner" {
  description = "Owning team identifier for governance and FinOps."
  type        = string

  validation {
    condition     = length(trimspace(var.owner)) >= 2
    error_message = "owner must be a non-empty team identifier."
  }
}

variable "cost_center" {
  description = "FinOps cost center code (cc-<dept>-<id>)."
  type        = string

  validation {
    condition     = can(regex("^cc-[a-z0-9-]+$", var.cost_center))
    error_message = "cost_center must match pattern ^cc-[a-z0-9-]+$."
  }
}

variable "max_image_count" {
  description = "Maximum number of tagged images to retain via lifecycle policy."
  type        = number
  default     = 15

  validation {
    condition     = var.max_image_count >= 5 && var.max_image_count <= 200
    error_message = "max_image_count must be between 5 and 200."
  }
}

variable "untagged_expiration_days" {
  description = "Days before untagged images expire."
  type        = number
  default     = 7

  validation {
    condition     = var.untagged_expiration_days >= 1 && var.untagged_expiration_days <= 30
    error_message = "untagged_expiration_days must be between 1 and 30."
  }
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN for repository encryption. Defaults to AES256."
  type        = string
  default     = null
}

variable "extra_tags" {
  description = "Additional tags merged with mandatory platform tags."
  type        = map(string)
  default     = {}
}
