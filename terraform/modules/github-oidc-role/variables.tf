variable "github_org" {
  description = "GitHub organization or username that owns the microservice repository."
  type        = string

  validation {
    condition     = can(regex("^[a-zA-Z0-9][a-zA-Z0-9-]{0,38}$", var.github_org))
    error_message = "github_org must be a valid GitHub organization or username."
  }
}

variable "service_name" {
  description = "Microservice repository name (kebab-case)."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{1,62}$", var.service_name))
    error_message = "service_name must be lowercase kebab-case."
  }
}

variable "allowed_branch" {
  description = "Git branch allowed to assume the OIDC role (e.g. main)."
  type        = string
  default     = "main"
}

variable "oidc_provider_arn" {
  description = "ARN of the existing GitHub Actions IAM OIDC provider in AWS."
  type        = string

  validation {
    condition     = can(regex("^arn:aws:iam::[0-9]{12}:oidc-provider/token\\.actions\\.githubusercontent\\.com$", var.oidc_provider_arn))
    error_message = "oidc_provider_arn must be a valid AWS IAM OIDC provider ARN for token.actions.githubusercontent.com."
  }
}

variable "ecr_repository_arn" {
  description = "Exact ECR repository ARN this service is permitted to push images to."
  type        = string

  validation {
    condition     = can(regex("^arn:aws:ecr:[a-z0-9-]+:[0-9]{12}:repository/.+$", var.ecr_repository_arn))
    error_message = "ecr_repository_arn must be a specific ECR repository ARN (wildcards are forbidden)."
  }
}

variable "owner" {
  description = "Owning team identifier."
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

variable "max_session_duration" {
  description = "Maximum IAM role session duration in seconds."
  type        = number
  default     = 3600
}
