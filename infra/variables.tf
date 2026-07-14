variable "aws_region" {
  description = "AWS region for the application."
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Lowercase name used to prefix resources."
  type        = string
  default     = "serverless-retail"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,31}$", var.project_name))
    error_message = "project_name must be 3-32 lowercase letters, numbers, or hyphens."
  }
}

variable "lambda_zip_path" {
  description = "Path to the Lambda deployment archive, relative to the infra directory."
  type        = string
  default     = "../build/lambda.zip"
}

variable "github_repository" {
  description = "GitHub repository in owner/name form."
  type        = string

  validation {
    condition     = can(regex("^[^/]+/[^/]+$", var.github_repository))
    error_message = "github_repository must use owner/name format."
  }
}

variable "github_branch" {
  description = "Branch allowed to assume the GitHub Actions deployment role."
  type        = string
  default     = "main"
}

variable "terraform_state_bucket_name" {
  description = "S3 state bucket created by the bootstrap portion of the workflow."
  type        = string
}

variable "create_github_oidc_provider" {
  description = "Create the account-wide GitHub Actions OIDC provider. Set false when one already exists."
  type        = bool
  default     = true
}

variable "github_oidc_provider_arn" {
  description = "Existing GitHub OIDC provider ARN when create_github_oidc_provider is false."
  type        = string
  default     = null

  validation {
    condition     = var.create_github_oidc_provider || var.github_oidc_provider_arn != null
    error_message = "github_oidc_provider_arn is required when provider creation is disabled."
  }
}

