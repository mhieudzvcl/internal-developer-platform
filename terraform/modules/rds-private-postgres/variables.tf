variable "identifier" {
  description = "RDS instance identifier in lowercase kebab-case."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,60}[a-z0-9]$", var.identifier))
    error_message = "identifier must be 4-62 chars, lowercase alphanumeric or hyphens, starting with a letter."
  }
}

variable "database_name" {
  description = "Initial logical database name (alphanumeric/underscores)."
  type        = string

  validation {
    condition     = can(regex("^[a-zA-Z][a-zA-Z0-9_]{1,62}$", var.database_name))
    error_message = "database_name must start with a letter and contain only alphanumeric characters or underscores."
  }
}

variable "master_username" {
  description = "Master administrator username."
  type        = string
  default     = "devforge_admin"

  validation {
    condition     = !contains(["admin", "root", "postgres"], lower(var.master_username))
    error_message = "master_username must not use default predictable names (admin, root, postgres)."
  }
}

variable "engine_version" {
  description = "PostgreSQL engine version."
  type        = string
  default     = "16.4"
}

variable "instance_class" {
  description = "RDS instance class."
  type        = string
  default     = "db.t4g.medium"
}

variable "allocated_storage" {
  description = "Initial storage size in GiB."
  type        = number
  default     = 50

  validation {
    condition     = var.allocated_storage >= 20 && var.allocated_storage <= 4096
    error_message = "allocated_storage must be between 20 and 4096 GiB."
  }
}

variable "max_allocated_storage" {
  description = "Maximum storage autoscaling limit in GiB."
  type        = number
  default     = 200
}

variable "subnet_ids" {
  description = "List of at least two private subnet IDs across distinct Availability Zones."
  type        = list(string)

  validation {
    condition     = length(var.subnet_ids) >= 2
    error_message = "At least 2 private subnet IDs are required for high-availability RDS subnet groups."
  }
}

variable "vpc_security_group_ids" {
  description = "Security group IDs restricting database ingress strictly to application workloads."
  type        = list(string)

  validation {
    condition     = length(var.vpc_security_group_ids) >= 1
    error_message = "At least one VPC security group ID must be attached."
  }
}

variable "backup_retention_period" {
  description = "Automated backup retention period in days (minimum 7 for compliance)."
  type        = number
  default     = 14

  validation {
    condition     = var.backup_retention_period >= 7 && var.backup_retention_period <= 35
    error_message = "backup_retention_period must be between 7 and 35 days."
  }
}

variable "multi_az" {
  description = "Enable Multi-AZ deployment for production high availability."
  type        = bool
  default     = true
}

variable "deletion_protection" {
  description = "Prevent accidental database deletion."
  type        = bool
  default     = true
}

variable "kms_key_arn" {
  description = "Optional KMS key ARN for RDS storage and Performance Insights encryption."
  type        = string
  default     = null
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

variable "environment" {
  description = "Deployment environment (dev, staging, prod)."
  type        = string
  default     = "prod"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}
